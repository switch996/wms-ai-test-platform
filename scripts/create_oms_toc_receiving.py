"""鍒涘缓 OMS TOC 鍏ュ簱鍗曪紝骞跺湪鎻愪氦鍓嶈嚜鍔ㄨˉ榻?SKU 灏哄閲嶉噺銆?""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CUSTOMER_CODE = "TEST"
DEFAULT_ENV = "uat"


def main() -> int:
    """瑙ｆ瀽鍛戒护琛屽弬鏁帮紝鍒涘缓 TOC 鍏ュ簱鍗曞苟杈撳嚭鍒涘缓缁撴灉銆?""
    args = parse_args()
    env_values = load_dotenv(ROOT / ".env")
    env = args.env.lower()
    customer_code = args.customer_code
    oms_base = env_value(env_values, "OMS", env, "BASE_URL", "http://uat.oms.clowark.com")
    wms_base = env_value(env_values, "WMS", env, "BASE_URL", "http://uat.wms.clowark.com")

    oms_token = load_storage_token(ROOT / f"artifacts/auth/oms_{env}.json", "OMS_SESSION")
    wms_token = load_storage_token(ROOT / f"artifacts/auth/wms_{env}.json", "WMS_SESSION")

    sku = args.sku.strip()
    warehouse_code = args.warehouse.strip()
    reference_no = args.reference or make_reference()
    expected_date = args.expected_date or tomorrow_date()

    measurement = lookup_sku_measurement(
        wms_base=wms_base,
        token=wms_token,
        warehouse_code=warehouse_code,
        customer_code=customer_code,
        sku=sku,
    )
    product = lookup_oms_product(oms_base=oms_base, token=oms_token, sku=sku)
    payload = build_receiving_payload(
        warehouse_code=warehouse_code,
        reference_no=reference_no,
        expected_date=expected_date,
        sku=sku,
        product_title=product.get("productTitle") or "",
        quantity=args.quantity,
        boxes=args.boxes,
        measurement=measurement,
        bulk_cargo_type=args.bulk_cargo_type,
        submit=args.submit,
    )

    if args.dry_run:
        print_json(
            {
                "dryRun": True,
                "referenceNo": reference_no,
                "measurementSource": measurement["source"],
                "measurement": measurement,
                "payload": payload,
            }
        )
        return 0

    response = post_json(oms_base, "/wms/front/receiving/save", oms_token, payload)
    receiving_code = read_receiving_code(response, reference_no, oms_base, oms_token)
    print_json(
        {
            "created": True,
            "receivingCode": receiving_code,
            "referenceNo": reference_no,
            "warehouseCode": warehouse_code,
            "sku": sku,
            "quantity": args.quantity,
            "boxes": args.boxes,
            "submitted": args.submit,
            "measurementSource": measurement["source"],
            "length": measurement["length"],
            "width": measurement["width"],
            "height": measurement["height"],
            "weight": measurement["weight"],
            "saveResponseCode": response.get("code"),
            "saveResponseMsg": response.get("msg"),
        }
    )
    return 0


def parse_args() -> argparse.Namespace:
    """璇诲彇鍒涘缓鍏ュ簱鍗曟墍闇€鐨勬渶灏忎笟鍔″弬鏁般€?""
    parser = argparse.ArgumentParser(description="鍒涘缓 OMS TOC 鍏ュ簱鍗曞苟鑷姩甯﹀叆 SKU 灏哄閲嶉噺")
    parser.add_argument("--env", default=DEFAULT_ENV, help="鐜鍚嶇О锛岄粯璁?uat")
    parser.add_argument("--warehouse", required=True, help="鐩殑浠撳簱缂栫爜锛屼緥濡?WTS91710A")
    parser.add_argument("--sku", required=True, help="OMS SKU锛屼緥濡?TEST-BUZ-SAMPLE-45")
    parser.add_argument("--quantity", required=True, type=positive_int, help="SKU 鎬绘暟閲?)
    parser.add_argument("--boxes", default=1, type=positive_int, help="绠辨暟锛岄粯璁?1")
    parser.add_argument("--customer-code", default=DEFAULT_CUSTOMER_CODE, help="瀹㈡埛浠ｇ爜锛岄粯璁?TEST")
    parser.add_argument("--reference", help="鍙傝€冨彿锛屼笉浼犲垯鑷姩鐢熸垚")
    parser.add_argument("--expected-date", help="棰勮鍒颁粨鏃ユ湡锛屾牸寮?YYYY-MM-DD锛屼笉浼犲垯榛樿鏄庡ぉ")
    parser.add_argument(
        "--bulk-cargo-type",
        default="BOX",
        choices=["BOX", "PALLET", "V20GP", "V40GP", "V45GP", "V20HQ", "V40HQ", "V45HQ", "V53HQ"],
        help="鍒颁粨鏂瑰紡锛岄粯璁?BOX",
    )
    parser.add_argument(
        "--bulk-cargo-type",
        default="BOX",
        choices=["BOX", "PALLET", "V20GP", "V40GP", "V45GP", "V20HQ", "V40HQ", "V45HQ", "V53HQ"],
        help="鍒颁粨鏂瑰紡锛岄粯璁?BOX",
    )
    parser.add_argument("--draft", action="store_true", help="淇濆瓨涓鸿崏绋?)
    parser.add_argument("--dry-run", action="store_true", help="鍙緭鍑?payload锛屼笉鍒涘缓鍗曟嵁")
    args = parser.parse_args()
    args.submit = not args.draft
    if args.quantity % args.boxes != 0:
        raise SystemExit("褰撳墠鑴氭湰鍙敮鎸佹瘡绠辨暟閲忕浉鍚岋紝quantity 蹇呴』鑳借 boxes 鏁撮櫎")
    return args


def positive_int(value: str) -> int:
    """鏍￠獙姝ｆ暣鏁板叆鍙傘€?""
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("蹇呴』鏄鏁存暟") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("蹇呴』澶т簬 0")
    return parsed


def load_dotenv(path: Path) -> dict[str, str]:
    """璇诲彇 .env 鏂囦欢涓殑鍩虹鐜閰嶇疆銆?""
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")
    return values


def env_value(values: dict[str, str], system: str, env: str, key: str, default: str) -> str:
    """鎸夌郴缁熷拰鐜璇诲彇閰嶇疆鍊笺€?""
    return os.environ.get(f"{system}_{env.upper()}_{key}") or values.get(f"{system}_{env.upper()}_{key}", default)


def load_storage_token(path: Path, storage_key: str) -> str:
    """浠?Playwright storage state 涓鍙栧墠绔櫥褰?token銆?""
    if not path.exists():
        raise SystemExit(f"缂哄皯鐧诲綍鎬佹枃浠? {path}")
    state = json.loads(path.read_text(encoding="utf-8"))
    for origin in state.get("origins", []):
        for item in origin.get("localStorage", []):
            if item.get("name") == storage_key:
                session = json.loads(item.get("value") or "{}")
                token = session.get("userToken")
                if token:
                    return token
    raise SystemExit(f"鐧诲綍鎬佷腑鏈壘鍒?token: {storage_key}")


def lookup_sku_measurement(
    *,
    wms_base: str,
    token: str,
    warehouse_code: str,
    customer_code: str,
    sku: str,
) -> dict[str, Any]:
    """浼樺厛鏌ヨ浠撳簱娴嬮噺鏁版嵁锛岀己澶辨椂鍥為€€鍟嗗搧涓绘暟鎹€?""
    warehouse_payload = {
        "warehouseCode": warehouse_code,
        "customerCode": customer_code,
        "productBarcodeList": [sku],
        "fnsku": "",
        "current": 1,
        "size": 20,
    }
    warehouse_resp = post_json(
        wms_base,
        "/wms/manage/product_warehouse_attribute/get_page_list",
        token,
        warehouse_payload,
    )
    records = get_records(warehouse_resp)
    record = first_exact(records, "productBarcode", sku, warehouse_code=warehouse_code)
    measurement = measurement_from_record(record, source="warehouse_attribute") if record else None
    if measurement:
        return measurement

    product_payload = {
        "productStatus": "",
        "customerCode": customer_code,
        "productTitleLike": "",
        "productBarcodeList": [sku],
        "productBarcodeLike": "",
        "referenceNoLike": "",
        "referenceNoList": None,
        "fnskuLike": "",
        "fnskuList": None,
        "current": 1,
        "size": 20,
    }
    product_resp = post_json(wms_base, "/wms/manage/product/get_page_list", token, product_payload)
    product_record = first_exact(get_records(product_resp), "productBarcode", sku)
    measurement = measurement_from_record(product_record, source="product_master") if product_record else None
    if measurement:
        return measurement

    raise SystemExit(f"SKU 涓绘暟鎹己灏戝昂瀵搁噸閲忥紝宸插仠姝㈠垱寤? sku={sku}, warehouse={warehouse_code}")


def lookup_oms_product(*, oms_base: str, token: str, sku: str) -> dict[str, Any]:
    """鏌ヨ OMS 鍟嗗搧 lite 鏁版嵁锛岀‘璁ゅ綋鍓嶅鎴蜂笅 SKU 鍙笅鍗曘€?""
    resp = post_json(oms_base, "/wms/front/product/get_lite_list", token, {"productSkuList": [sku]})
    data = resp.get("data")
    if not isinstance(data, list):
        raise SystemExit(f"OMS SKU 鏌ヨ鍝嶅簲鏍煎紡寮傚父: sku={sku}")
    for record in data:
        if record.get("productSku") == sku:
            return record
    raise SystemExit(f"OMS 鏈壘鍒?SKU锛屽凡鍋滄鍒涘缓: sku={sku}")


def measurement_from_record(record: dict[str, Any], *, source: str) -> dict[str, Any] | None:
    """浠庢帴鍙ｈ褰曚腑鎻愬彇闀垮楂樺拰閲嶉噺锛屼换涓€缂哄け鍒欒涓轰笉鍙敤銆?""
    length = first_decimal(record, "actualProductLength", "productLength")
    width = first_decimal(record, "actualProductWidth", "productWidth")
    height = first_decimal(record, "actualProductHeight", "productHeight")
    weight = first_decimal(record, "actualProductWeight", "productWeight")
    if not all_positive(length, width, height, weight):
        return None
    return {
        "source": source,
        "length": str(length),
        "width": str(width),
        "height": str(height),
        "weight": str(weight),
    }


def first_decimal(record: dict[str, Any], *keys: str) -> Decimal | None:
    """璇诲彇绗竴涓湁鏁堟暟瀛楀瓧娈点€?""
    for key in keys:
        value = record.get(key)
        if value is None or value == "":
            continue
        try:
            return Decimal(str(value))
        except (InvalidOperation, ValueError):
            continue
    return None


def all_positive(*values: Decimal | None) -> bool:
    """鍒ゆ柇灏哄閲嶉噺鏄惁鍏ㄩ儴涓烘鏁般€?""
    return all(value is not None and value > 0 for value in values)


def build_receiving_payload(
    *,
    warehouse_code: str,
    reference_no: str,
    expected_date: str,
    sku: str,
    product_title: str,
    quantity: int,
    boxes: int,
    measurement: dict[str, Any],
    bulk_cargo_type: str,
    submit: bool,
) -> dict[str, Any]:
    """鎸?OMS 鍓嶇淇濆瓨鎺ュ彛缁勮 TOC 鍏ュ簱鍗?payload銆?""
    per_box_quantity = quantity // boxes
    return {
        "businessType": "toc",
        "attachmentList": [],
        "receivingCode": "",
        "receivingType": 0,
        "incomeType": 0,
        "isWholePallet": 0,
        "transitWarehouseCode": "",
        "smCode": "",
        "toWarehouseCode": warehouse_code,
        "referenceNo": reference_no,
        "trackingNumber": reference_no,
        "expectedDate": expected_date,
        "receivingDescription": "",
        "taxType": "",
        "customerType": "",
        "vatTaxCode": "",
        "platformReferenceCode": reference_no,
        "containerType": "",
        "bulkCargoType": bulk_cargo_type,
        "palletQuantity": "",
        "deliveryToWarehouseMethod": 0,
        "attachment": {"data": "", "name": ""},
        "boxList": [
            {
                "boxId": uuid.uuid4().hex,
                "boxQty": boxes,
                "customerBoxCode": "",
                "boxWeight": measurement["weight"],
                "boxLength": measurement["length"],
                "boxWidth": measurement["width"],
                "boxHeight": measurement["height"],
                "boxSkuList": [
                    {
                        "productSku": sku,
                        "productTitle": product_title,
                        "quantity": per_box_quantity,
                    }
                ],
            }
        ],
        "regions": [],
        "collectAddressInfo": {
            "stateId": 0,
            "cityId": 0,
            "districtId": 0,
            "address": "",
            "contacter": "",
            "phone": "",
            "isDefault": 0,
        },
        "isVerify": submit,
    }


def post_json(base_url: str, path: str, token: str, payload: dict[str, Any]) -> dict[str, Any]:
    """璋冪敤鍓嶇 JSON 鎺ュ彛骞舵牎楠屼笟鍔″搷搴旂爜銆?""
    url = f"{base_url.rstrip('/')}/{path.lstrip('/')}"
    headers = {
        "Content-Type": "application/json;charset=UTF-8",
        "Accept": "application/json, text/plain, */*",
        "Origin": base_url.rstrip("/"),
        "Referer": base_url.rstrip("/") + "/",
        "Authorization": f"Bearer {token}",
        "lang": "zh-cn",
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise SystemExit(f"鎺ュ彛 HTTP 璋冪敤澶辫触: {url}, status={exc.code}, body={body}") from exc
    except urllib.error.URLError as exc:
        raise SystemExit(f"鎺ュ彛缃戠粶璋冪敤澶辫触: {url}, err={exc}") from exc
    if str(data.get("code")) != "200":
        raise SystemExit(f"鎺ュ彛涓氬姟璋冪敤澶辫触: {url}, code={data.get('code')}, msg={data.get('msg')}")
    return data


def get_records(response: dict[str, Any]) -> list[dict[str, Any]]:
    """浠庡垎椤靛搷搴斾腑璇诲彇 records銆?""
    data = response.get("data")
    if not isinstance(data, dict):
        return []
    records = data.get("records")
    return records if isinstance(records, list) else []


def first_exact(
    records: list[dict[str, Any]],
    key: str,
    expected: str,
    *,
    warehouse_code: str | None = None,
) -> dict[str, Any] | None:
    """浠?records 涓彇绮剧‘鍖归厤鐨勪笟鍔¤褰曘€?""
    for record in records:
        if record.get(key) != expected:
            continue
        if warehouse_code and record.get("warehouseCode") != warehouse_code:
            continue
        return record
    return None


def read_receiving_code(response: dict[str, Any], reference_no: str, oms_base: str, token: str) -> str | None:
    """浠庝繚瀛樺搷搴旀垨鍒楄〃鏌ヨ涓鍙栧叆搴撳崟鍙枫€?""
    data = response.get("data")
    if isinstance(data, dict) and data.get("receivingCode"):
        return data["receivingCode"]
    if isinstance(data, str) and data:
        return data
    page = post_json(
        oms_base,
        "/wms/front/receiving/get_page_list",
        token,
        {
            "receivingStatus": None,
            "putawayStatus": None,
            "referenceNo": reference_no,
            "receivingCode": "",
            "current": 1,
            "size": 20,
        },
    )
    for record in get_records(page):
        if record.get("referenceNo") == reference_no:
            return record.get("receivingCode")
    return None


def make_reference() -> str:
    """鐢熸垚 UAT 鑷姩鍖栧弬鑰冨彿銆?""
    return "AI-TOC-" + datetime.now().strftime("%Y%m%d-%H%M%S")


def tomorrow_date() -> str:
    """杩斿洖榛樿棰勮鍒颁粨鏃ユ湡銆?""
    return (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")


def print_json(data: dict[str, Any]) -> None:
    """鎸?UTF-8 JSON 杈撳嚭缁撴灉銆?""
    json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    raise SystemExit(main())

