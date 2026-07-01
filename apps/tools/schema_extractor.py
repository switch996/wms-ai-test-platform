from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha1
from html.parser import HTMLParser
import json
import re


UNSAFE_FILENAME_CHARS = re.compile(r'[\\/:*?"<>|#]+')


class HtmlNode:
    """用于本地测试的轻量级 HTML 节点。"""

    def __init__(self, tag: str, attrs: dict[str, str], parent: "HtmlNode | None" = None):
        self.tag = tag
        self.attrs = attrs
        self.parent = parent
        self.children: list[HtmlNode] = []
        self.text_parts: list[str] = []

    def text(self) -> str:
        """返回节点及子节点的可见文本。"""
        parts = list(self.text_parts)
        for child in self.children:
            parts.append(child.text())
        return normalize_text("".join(parts))


class _TreeParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = HtmlNode("document", {})
        self.current = self.root

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        node = HtmlNode(tag, {key: value or "" for key, value in attrs}, self.current)
        self.current.children.append(node)
        if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source"}:
            self.current = node

    def handle_endtag(self, tag: str):
        node = self.current
        while node.parent is not None:
            if node.tag == tag:
                self.current = node.parent
                return
            node = node.parent

    def handle_data(self, data: str):
        self.current.text_parts.append(data)


def build_page_schema_from_html(
    html: str,
    system: str,
    route: str,
    url: str,
    menu_path: list[str],
) -> dict:
    """从静态 HTML 构建页面 Schema。

    该方法用于单测和离线调试，按当前页面初始 DOM 提取表单、按钮、表格、
    Tab、分页和稳定选择器信息。返回值结构与抓取产物 JSON 保持一致。
    """
    parser = _TreeParser()
    parser.feed(html)
    root = parser.root
    title = _extract_title(root, menu_path)
    fields = _extract_fields(root)
    toolbar = _extract_toolbar(root)
    columns, row_actions = _extract_table(root)
    warnings = _build_warnings(fields, toolbar, columns)
    data_test_ids = _collect_attr_values(root, {"data-testid", "data-test-id", "data-qa"})
    unique_ids = _collect_attr_values(root, {"id"})

    return {
        "schemaVersion": "1.0",
        "system": system.upper(),
        "capturedAt": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "menuPath": menu_path,
        "route": route,
        "title": title,
        "url": url,
        "searchForm": {"fields": fields},
        "toolbar": toolbar,
        "table": {
            "selector": ".el-table" if _find_first_by_class(root, "el-table") else "table",
            "columns": columns,
            "rowActions": row_actions,
            "pagination": _extract_pagination(root),
        },
        "tabs": _extract_tabs(root),
        "modals": _extract_modals(root),
        "rawAnchors": {
            "uniqueIds": unique_ids,
            "dataTestIds": data_test_ids,
        },
        "warnings": warnings,
    }


async def extract(page, route: dict) -> dict:
    """从 Playwright 页面抓取页面 Schema。

    page 是已打开目标路由的 Playwright Page，route 包含 system、route、url、
    menuPath 等业务上下文。返回当前页面初始可见 DOM 对应的 Schema 字典。
    """
    html = await page.content()
    return build_page_schema_from_html(
        html=html,
        system=route["system"],
        route=route["route"],
        url=page.url,
        menu_path=route["menuPath"],
    )


def enrich_schema_with_network_evidence(schema: dict, evidence_items: list[dict]) -> dict:
    """基于已抓到的接口响应做保守字段补全。"""
    mappings = [
        {
            "labels": {"目的仓库", "发货仓库"},
            "type": "select",
            "url_suffix": "/wms/front/warehouse/get_list",
            "label_key": "warehouseName",
            "value_key": "warehouseId",
        },
        {
            "labels": {"销售平台"},
            "type": "select",
            "url_suffix": "/wms/front/platform/get_list",
            "label_key": "platformName",
            "value_key": "platformCode",
        },
        {
            "labels": {"国家/地区"},
            "type": "select",
            "url_suffix": "/wms/front/country/get_list",
            "label_key": "countryName",
            "value_key": "countryCode",
        },
        {
            "labels": {"物流产品"},
            "type": "select",
            "url_suffix": "/wms/front/shipping_method/get_list",
            "label_key": "smNameCn",
            "value_key": "smCode",
            "option_mode": "dynamic_only",
            "label_template": "[{smCode}]{smNameCn}",
            "depends_on": ["发货仓库", "物流业务类型"],
            "filters": ["warehouseCodeList", "warehouseIdList", "logisticsBusinessType", "orderBusinessType"],
        },
    ]
    fields = schema.get("searchForm", {}).get("fields", [])
    for mapping in mappings:
        payload_items = _network_data_list(evidence_items, mapping["url_suffix"])
        if not payload_items:
            continue
        options = _options_from_payload(payload_items, mapping["label_key"], mapping["value_key"])
        if mapping.get("option_mode") != "dynamic_only" and not options:
            continue
        for field in fields:
            if field.get("type") != mapping["type"]:
                continue
            if field.get("label") not in mapping["labels"]:
                continue
            if field.get("options") and mapping.get("option_mode") != "dynamic_only":
                continue
            if mapping.get("option_mode") != "dynamic_only":
                field["options"] = options
            options_source = {
                "type": "network",
                "urlSuffix": mapping["url_suffix"],
                "valueKey": mapping["value_key"],
            }
            if mapping.get("option_mode") == "dynamic_only":
                options_source["mode"] = "dynamic"
                options_source["labelTemplate"] = mapping["label_template"]
                options_source["dependsOn"] = _present_field_labels(fields, mapping["depends_on"])
                options_source["filters"] = mapping["filters"]
            else:
                options_source["labelKey"] = mapping["label_key"]
            field["optionsSource"] = options_source
    return schema


def safe_schema_filename(menu_path: list[str], route: str, max_length: int = 120) -> str:
    """生成保留中文语义且适配 Windows 的 Schema 文件名。

    menu_path 用于提升人工检索性，route 用于降低重名概率。返回带 .json 后缀
    的文件名；当文件名过长时会追加短 hash 后截断。
    """
    route_part = route.strip("/") or "home"
    raw = "__".join([*menu_path, route_part])
    filename = UNSAFE_FILENAME_CHARS.sub("_", raw)
    filename = re.sub(r"\s+", "_", filename).strip("._ ")
    filename = filename or "page"
    suffix = ".json"
    if len(filename) + len(suffix) > max_length:
        digest = sha1(raw.encode("utf-8")).hexdigest()[:8]
        keep = max_length - len(suffix) - len(digest) - 1
        filename = f"{filename[:keep]}_{digest}"
    return f"{filename}{suffix}"


def structural_schema_hash(schema: dict) -> str:
    """计算忽略运行期元数据后的页面结构 hash。"""
    normalized = _strip_runtime_metadata(schema)
    payload = json.dumps(normalized, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return sha1(payload.encode("utf-8")).hexdigest()


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def _strip_runtime_metadata(value):
    if isinstance(value, dict):
        return {
            key: _strip_runtime_metadata(item)
            for key, item in value.items()
            if key not in {"capturedAt"}
        }
    if isinstance(value, list):
        return [_strip_runtime_metadata(item) for item in value]
    return value


def _extract_title(root: HtmlNode, menu_path: list[str]) -> str:
    breadcrumbs = [_node.text() for _node in _find_by_class(root, "el-breadcrumb__inner") if _node.text()]
    if breadcrumbs:
        return breadcrumbs[-1]
    heading = _extract_visible_heading(root)
    if heading:
        return heading
    title = _find_first(root, lambda node: node.tag == "title")
    title_text = title.text() if title and title.text() else ""
    if title_text and not _looks_like_site_title(title_text):
        return title_text
    return menu_path[-1] if menu_path else title_text


def _extract_visible_heading(root: HtmlNode) -> str:
    for tag in ("h1", "h2", "h3"):
        for node in _find(root, lambda current: current.tag == tag and current.text()):
            text = node.text()
            if text:
                return text
    return ""


def _looks_like_site_title(title: str) -> bool:
    normalized = normalize_text(title)
    return normalized in {"WTS 客户中心", "WTS 海外仓"}


def _looks_like_picker_panel_title(title: str) -> bool:
    normalized = normalize_text(title)
    return "今天" in normalized and "昨天" in normalized and "年" in normalized and "月" in normalized


def _extract_fields(root: HtmlNode) -> list[dict]:
    fields = []
    for form in _find(root, lambda node: node.tag == "form" or _has_class(node, "el-form")):
        fields.extend(_extract_number_range_fields(form))
        fields.extend(_extract_date_range_fields(form))
        controls = _form_controls(form)
        for control in controls:
            label = _find_label_for(form, control)
            field = {
                "label": label,
                "name": _field_name(control),
                "type": _field_type(control),
                "placeholder": control.attrs.get("placeholder", ""),
                "required": "required" in control.attrs,
                "selector": _selector_for(control),
            }
            if control.tag == "select":
                field["options"] = [
                    {"label": option.text(), "value": option.attrs.get("value", option.text())}
                    for option in _find(control, lambda node: node.tag == "option")
                ]
            fields.append(field)
        fields.extend(_extract_radio_group_fields(form))
        fields.extend(_extract_button_group_fields(form))
    if fields:
        return _dedupe_fields(fields)
    return _extract_standalone_fields(root)


def _extract_toolbar(root: HtmlNode) -> list[dict]:
    table = _find_first_by_class(root, "el-table") or _find_first(root, lambda node: node.tag == "table")
    buttons = [
        button
        for button in _find(root, lambda node: node.tag == "button" or _is_download_link(node))
        if _is_toolbar_button(button, table)
    ]
    return _dedupe_actions(
        [
            {
                "text": button.text(),
                "kind": _button_kind(button),
                "danger": _has_class(button, "el-button--danger") or button.text() in {"删除", "作废", "取消"},
                "selector": {"primary": f"{button.tag}:has-text('{button.text()}')"},
            }
            for button in buttons
            if button.text()
        ]
    )


def _extract_table(root: HtmlNode) -> tuple[list[dict], list[dict]]:
    table = _find_first_by_class(root, "el-table") or _find_first(root, lambda node: node.tag == "table")
    if not table:
        return [], []
    headers = _find(table, lambda node: node.tag == "th")
    columns = [
        {
            "title": header.text(),
            "dataIndex": header.attrs.get("data-prop") or header.attrs.get("data-index") or "",
            "sortable": _has_class(header, "is-sortable") or header.attrs.get("aria-sort") in {"ascending", "descending"},
        }
        for header in headers
        if header.text()
    ]
    action_indexes = _action_column_indexes(headers)
    row_actions = _extract_row_actions(table, action_indexes)
    return columns, _dedupe_actions(row_actions)


def _extract_pagination(root: HtmlNode) -> dict:
    pagination = _find_first_by_class(root, "el-pagination")
    if not pagination:
        return {"exists": False, "selector": "", "sizes": []}
    sizes = []
    for option in _find(pagination, lambda node: node.tag == "option"):
        match = re.search(r"\d+", option.attrs.get("value") or option.text())
        if match:
            sizes.append(int(match.group(0)))
    return {"exists": True, "selector": ".el-pagination", "sizes": sizes}


def _extract_tabs(root: HtmlNode) -> list[dict]:
    return [
        {
            "text": tab.text(),
            "active": _has_class(tab, "is-active") or tab.attrs.get("aria-selected") == "true",
            "selector": {"primary": f".el-tabs__item:has-text('{tab.text()}')"},
        }
        for tab in _find_by_class(root, "el-tabs__item")
        if tab.text()
    ]


def _extract_modals(root: HtmlNode) -> list[dict]:
    modals = []
    for modal in _find(root, lambda node: _has_class(node, "el-dialog")):
        style = modal.attrs.get("style", "")
        if "display: none" not in style.replace(" ", "").lower():
            title = modal.text()
            if not title or _looks_like_picker_panel_title(title):
                continue
            modals.append({"title": title, "selector": {"primary": ".el-dialog"}})
    return modals


def _selector_for(node: HtmlNode) -> dict:
    if _has_class(node, "el-radio-group"):
        radio_name = _radio_group_name(node)
        if radio_name:
            return {"primary": f"input[name='{radio_name}'][type='radio']", "fragile": True}
    if _has_class(node, "el-button-group"):
        return {"primary": ".el-button-group", "fragile": True}
    if _has_class(node, "el-upload"):
        upload_input = _find_first(node, lambda current: current.tag == "input" and current.attrs.get("type") == "file")
        if upload_input and upload_input.attrs.get("name"):
            return {"primary": f"input[type='file'][name='{upload_input.attrs['name']}']"}
    for attr in ("data-test-id", "data-testid", "data-qa"):
        if node.attrs.get(attr):
            return {"primary": f"[{attr}='{node.attrs[attr]}']"}
    node_id = node.attrs.get("id")
    if node_id and not re.search(r"\d{6,}$", node_id):
        return {"primary": f"#{node_id}"}
    aria = node.attrs.get("aria-label")
    if aria:
        return {"primary": f"[aria-label='{aria}']"}
    placeholder = node.attrs.get("placeholder")
    if placeholder:
        return {"primary": f"{node.tag}[placeholder='{placeholder}']", "fragile": True}
    return {"primary": _css_path(node), "fragile": True}


def _field_type(node: HtmlNode) -> str:
    if _has_class(node, "el-radio-group"):
        return "radio_group"
    if _has_class(node, "el-button-group"):
        return "button_group"
    select_wrapper = _find_ancestor(node, lambda current: _has_class(current, "el-select"))
    if select_wrapper is not None:
        return "select"
    date_wrapper = _find_ancestor(node, lambda current: _has_class(current, "el-date-editor"))
    if date_wrapper is not None:
        if "range" in date_wrapper.attrs.get("class", "").lower():
            return "date_range"
        return "date"
    if _has_class(node, "el-tree") or node.attrs.get("role") == "tree":
        return "tree"
    if _has_class(node, "el-upload"):
        return "upload"
    if node.tag == "select":
        if "multiple" in node.attrs:
            return "multi_select"
        return "select"
    if node.tag == "textarea":
        return "textarea"
    input_type = node.attrs.get("type", "text")
    if input_type == "file":
        return "upload"
    if _has_class(node, "el-range-input") or "range" in node.attrs.get("name", "").lower():
        return "date_range"
    if input_type in {"date", "datetime-local", "month"}:
        return "date"
    return "input"


def _find_label_for(form: HtmlNode, control: HtmlNode) -> str:
    control_id = control.attrs.get("id")
    if control_id:
        label = _find_first(form, lambda node: node.tag == "label" and node.attrs.get("for") == control_id)
        if label:
            return label.text()
    form_item = _find_ancestor(control, lambda node: _has_class(node, "el-form-item"))
    if form_item:
        label = _find_first(
            form_item,
            lambda node: _has_class(node, "el-form-item__label") or node.tag == "label",
        )
        if label and label.text():
            return label.text()
    attr_label = _ancestor_attr_label(control)
    if attr_label:
        return attr_label
    upload_label = _upload_control_label(control)
    if upload_label:
        return upload_label
    structural_label = _structural_control_label(control)
    if structural_label:
        return structural_label
    fallback = control.attrs.get("aria-label") or control.attrs.get("placeholder") or control.attrs.get("name", "")
    return fallback


def _extract_standalone_fields(root: HtmlNode) -> list[dict]:
    scope = _find_first_by_class(root, "page-main") or root
    fields = []
    for control in _find(scope, lambda node: _is_standalone_control(node)):
        field = {
            "label": _standalone_field_label(control),
            "name": _field_name(control),
            "type": _field_type(control),
            "placeholder": control.attrs.get("placeholder", ""),
            "required": "required" in control.attrs,
            "selector": _selector_for(control),
        }
        if control.tag == "select":
            field["options"] = [
                {"label": option.text(), "value": option.attrs.get("value", option.text())}
                for option in _find(control, lambda node: node.tag == "option")
            ]
        fields.append(field)
    return _dedupe_fields(fields)


def _form_controls(form: HtmlNode) -> list[HtmlNode]:
    return _find(
        form,
        lambda node: _is_supported_form_control(node)
        and not _has_class(node, "el-radio-group")
        and not _has_class(node, "el-button-group")
        and _find_ancestor(node, lambda current: _has_class(current, "hf_number_range")) is None
        and _find_ancestor(node, lambda current: _has_class(current, "el-date-editor") and "range" in current.attrs.get("class", "").lower()) is None
        and not _is_noise_form_control(node)
        and not (node.tag == "input" and _find_ancestor(node, lambda current: _has_class(current, "el-upload")))
        and not _is_hidden_node(node),
    )


def _extract_number_range_fields(form: HtmlNode) -> list[dict]:
    fields = []
    for group in _find(form, lambda node: _has_class(node, "hf_number_range")):
        if _is_hidden_node(group) or _is_overlay_node(group):
            continue
        start_input = _find_first(group, lambda current: current.tag == "input")
        if start_input is None:
            continue
        label = _number_range_label(group) or _structural_control_label(start_input)
        fields.append(
            {
                "label": label,
                "name": _field_name(start_input),
                "type": "number_range",
                "placeholder": "",
                "required": False,
                "selector": _selector_for(start_input),
            }
        )
    return fields


def _extract_date_range_fields(form: HtmlNode) -> list[dict]:
    fields = []
    for group in _find(form, lambda node: _has_class(node, "el-date-editor") and "range" in node.attrs.get("class", "").lower()):
        if _is_hidden_node(group) or _is_overlay_node(group):
            continue
        start_input = _find_first(group, lambda current: current.tag == "input")
        if start_input is None:
            continue
        fields.append(
            {
                "label": _date_range_label(form, group, start_input),
                "name": _field_name(start_input),
                "type": "date_range",
                "placeholder": "",
                "required": False,
                "selector": _selector_for(start_input),
            }
        )
    return fields


def _extract_radio_group_fields(form: HtmlNode) -> list[dict]:
    fields = []
    for group in _find(form, lambda node: _has_class(node, "el-radio-group")):
        if _is_hidden_node(group) or _is_overlay_node(group):
            continue
        options = _radio_group_options(group)
        if not options:
            continue
        fields.append(
            {
                "label": _find_label_for(form, group),
                "name": _field_name(group),
                "type": _field_type(group),
                "placeholder": "",
                "required": False,
                "selector": _selector_for(group),
                "options": options,
            }
        )
    return fields


def _extract_button_group_fields(form: HtmlNode) -> list[dict]:
    fields = []
    for group in _find(form, lambda node: _has_class(node, "el-button-group")):
        if _is_hidden_node(group) or _is_overlay_node(group):
            continue
        options = _button_group_options(group)
        if not options:
            continue
        label = _find_label_for(form, group)
        if not label:
            label = "/".join(option["label"] for option in options[:2])
        fields.append(
            {
                "label": label,
                "name": _field_name(group),
                "type": _field_type(group),
                "placeholder": "",
                "required": False,
                "selector": _selector_for(group),
                "options": options,
            }
        )
    return fields


def _button_kind(node: HtmlNode) -> str:
    if _is_download_link(node) or "下载" in node.text():
        return "download"
    if _has_class(node, "el-button--primary"):
        return "primary"
    return "default"


def _is_download_link(node: HtmlNode) -> bool:
    return node.tag == "a" and ("download" in node.attrs or _has_class(node, "el-button") or "下载" in node.text())


def _is_toolbar_button(node: HtmlNode, table: HtmlNode | None) -> bool:
    if not node.text():
        return False
    if _is_hidden_node(node) or _is_overlay_node(node):
        return False
    if _has_class(node, "el-pagination") or _find_ancestor(node, lambda current: _has_class(current, "el-pagination")):
        return False
    if table and _is_descendant(node, table):
        return False
    if table and _find_ancestor(node, lambda current: current.tag == "form" or _has_class(current, "el-form")):
        return False
    return True


def _is_supported_form_control(node: HtmlNode) -> bool:
    return (
        node.tag in {"input", "select", "textarea"}
        or _has_class(node, "el-radio-group")
        or _has_class(node, "el-button-group")
        or _has_class(node, "el-tree")
        or _has_class(node, "el-upload")
        or node.attrs.get("role") == "tree"
    )


def _is_standalone_control(node: HtmlNode) -> bool:
    if not _is_supported_form_control(node):
        return False
    if _is_noise_form_control(node) or _is_hidden_node(node) or _is_overlay_node(node):
        return False
    if _find_ancestor(node, lambda current: current.tag == "form" or _has_class(current, "el-form")):
        return False
    if node.tag == "input" and _find_ancestor(node, lambda current: _has_class(current, "el-upload")):
        return False
    return True


def _is_noise_form_control(node: HtmlNode) -> bool:
    if node.tag != "input":
        return False
    return node.attrs.get("type", "text").lower() in {
        "hidden",
        "radio",
        "checkbox",
        "button",
        "submit",
        "reset",
        "image",
    }


def _is_hidden_node(node: HtmlNode) -> bool:
    current: HtmlNode | None = node
    while current is not None:
        style = current.attrs.get("style", "").replace(" ", "").lower()
        if (
            "display:none" in style
            or "visibility:hidden" in style
            or current.attrs.get("hidden") is not None
            or current.attrs.get("aria-hidden") == "true"
        ):
            return True
        current = current.parent
    return False


def _is_overlay_node(node: HtmlNode) -> bool:
    current: HtmlNode | None = node
    while current is not None:
        class_attr = current.attrs.get("class", "").lower()
        if current.attrs.get("role") == "dialog":
            return True
        if any(keyword in class_attr for keyword in ("popper", "picker-panel", "dialog")):
            return True
        current = current.parent
    return False


def _find(root: HtmlNode, predicate) -> list[HtmlNode]:
    matches = []
    for child in root.children:
        if predicate(child):
            matches.append(child)
        matches.extend(_find(child, predicate))
    return matches


def _find_first(root: HtmlNode, predicate) -> HtmlNode | None:
    for node in _find(root, predicate):
        return node
    return None


def _find_ancestor(node: HtmlNode, predicate) -> HtmlNode | None:
    current = node.parent
    while current is not None:
        if predicate(current):
            return current
        current = current.parent
    return None


def _find_by_class(root: HtmlNode, class_name: str) -> list[HtmlNode]:
    return _find(root, lambda node: _has_class(node, class_name))


def _find_first_by_class(root: HtmlNode, class_name: str) -> HtmlNode | None:
    return _find_first(root, lambda node: _has_class(node, class_name))


def _has_class(node: HtmlNode, class_name: str) -> bool:
    return class_name in node.attrs.get("class", "").split()


def _is_descendant(node: HtmlNode, ancestor: HtmlNode) -> bool:
    current = node.parent
    while current is not None:
        if current is ancestor:
            return True
        current = current.parent
    return False


def _previous_label(node: HtmlNode) -> str:
    current = node
    while current.parent is not None:
        siblings = current.parent.children
        current_index = siblings.index(current)
        for sibling in reversed(siblings[:current_index]):
            label = _last_label_text(sibling)
            if label:
                return label
        current = current.parent
    return ""


def _last_label_text(node: HtmlNode) -> str:
    labels = _find(node, lambda current: current.tag == "label" or _has_class(current, "el-form-item__label"))
    if labels:
        return labels[-1].text()
    if node.tag == "label" or _has_class(node, "el-form-item__label"):
        return node.text()
    return ""


def _looks_like_counter_label(label: str) -> bool:
    return bool(re.fullmatch(r".+\(\d+\)", label))


def _standalone_field_label(control: HtmlNode) -> str:
    structural_label = _structural_control_label(control)
    if structural_label:
        return structural_label
    fallback = control.attrs.get("aria-label") or control.attrs.get("placeholder") or _field_name(control)
    return fallback


def _field_name(control: HtmlNode) -> str:
    direct_name = control.attrs.get("name") or control.attrs.get("id") or ""
    if direct_name:
        return direct_name
    if _has_class(control, "el-radio-group"):
        radio_name = _radio_group_name(control)
        if radio_name:
            return radio_name
    if _has_class(control, "el-button-group"):
        label = _find_label_for(control, control)
        if label:
            return label
        options = _button_group_options(control)
        if options:
            return "|".join(option["value"] for option in options)
    if _has_class(control, "el-upload"):
        upload_input = _find_first(control, lambda current: current.tag == "input" and current.attrs.get("type") == "file")
        if upload_input:
            return upload_input.attrs.get("name") or upload_input.attrs.get("id") or "file"
    return ""


def _structural_control_label(control: HtmlNode) -> str:
    input_group = _find_ancestor(control, lambda current: _has_class(current, "el-input-group"))
    if input_group is not None:
        prepend = _find_first(input_group, lambda current: _has_class(current, "el-input-group__prepend"))
        if prepend and prepend.text():
            return prepend.text()
    select_wrapper = _find_ancestor(control, lambda current: _has_class(current, "el-select"))
    if select_wrapper is not None:
        selection = _find_first(select_wrapper, lambda current: _has_class(current, "el-select__selection"))
        if selection and selection.text():
            return selection.text()
    return ""


def _ancestor_attr_label(control: HtmlNode) -> str:
    current = control
    while current is not None:
        label = normalize_text(current.attrs.get("label", ""))
        if label:
            return label
        current = current.parent
    return ""


def _date_range_label(form: HtmlNode, group: HtmlNode, start_input: HtmlNode) -> str:
    label = _find_label_for(form, group)
    if label:
        return label
    label = _structural_control_label(start_input)
    if label:
        return label
    label = _structural_control_label(group)
    if label:
        return label
    return start_input.attrs.get("placeholder", "")


def _upload_control_label(control: HtmlNode) -> str:
    upload_wrapper = control if _has_class(control, "el-upload") else _find_ancestor(control, lambda current: _has_class(current, "el-upload"))
    if upload_wrapper is None:
        return ""
    text = upload_wrapper.text()
    if text:
        return text
    card = _find_ancestor(
        upload_wrapper,
        lambda current: _has_class(current, "page_card") or _has_class(current, "el-card"),
    )
    if card is not None:
        title = _find_first(
            card,
            lambda current: _has_class(current, "hf_header_title") or _has_class(current, "el-card__header"),
        )
        if title and title.text():
            return title.text()
    return ""


def _number_range_label(group: HtmlNode) -> str:
    prepend = _find_first(group, lambda current: _has_class(current, "hf_prepend_label"))
    if prepend and prepend.text():
        return prepend.text()
    selection = _find_first(group, lambda current: _has_class(current, "el-select__selection"))
    if selection and selection.text():
        return selection.text()
    return ""


def _radio_group_name(group: HtmlNode) -> str:
    radio = _find_first(group, lambda current: current.tag == "input" and current.attrs.get("type") == "radio")
    if radio:
        return radio.attrs.get("name", "")
    return ""


def _radio_group_options(group: HtmlNode) -> list[dict]:
    options = []
    seen = set()
    radios = _find(group, lambda current: current.tag == "input" and current.attrs.get("type") == "radio")
    for radio in radios:
        wrapper = _find_ancestor(radio, lambda current: current.tag == "label")
        label_node = _find_first(wrapper, lambda current: current.tag == "span") if wrapper else None
        label = label_node.text() if label_node and label_node.text() else (wrapper.text() if wrapper else "")
        value = radio.attrs.get("value", "")
        if not label or value == "":
            continue
        key = (label, value)
        if key in seen:
            continue
        seen.add(key)
        options.append({"label": label, "value": value})
    return options


def _button_group_options(group: HtmlNode) -> list[dict]:
    options = []
    seen = set()
    for button in _find(group, lambda current: current.tag == "button" and current.text()):
        label = button.text()
        value = button.attrs.get("value") or label
        key = (label, value)
        if key in seen:
            continue
        seen.add(key)
        options.append({"label": label, "value": value})
    return options


def _collect_attr_values(root: HtmlNode, names: set[str]) -> list[str]:
    values = []
    for node in _find(root, lambda current: any(current.attrs.get(name) for name in names)):
        for name in names:
            value = node.attrs.get(name)
            if value and value not in values:
                values.append(value)
    return values


def _dedupe_actions(actions: list[dict]) -> list[dict]:
    seen = set()
    result = []
    for action in actions:
        key = (action["text"], action["selector"]["primary"])
        if key not in seen:
            seen.add(key)
            result.append(action)
    return result


def _dedupe_fields(fields: list[dict]) -> list[dict]:
    seen = set()
    result = []
    for field in fields:
        selector = field.get("selector", {}).get("primary", "")
        key = (field.get("name", ""), field.get("type", ""), selector)
        if key in seen:
            continue
        seen.add(key)
        result.append(field)
    return result


def _build_warnings(fields: list[dict], toolbar: list[dict], columns: list[dict]) -> list[str]:
    warnings: list[str] = []
    if not fields and not toolbar and not columns:
        warnings.append("页面初始可见结构为空，可能需要额外交互后才能暴露业务控件")
    empty_label_count = sum(1 for field in fields if not str(field.get("label", "")).strip())
    if empty_label_count:
        warnings.append(f"存在{empty_label_count}个字段标签为空")
    return warnings


def _network_data_list(evidence_items: list[dict], url_suffix: str) -> list[dict]:
    for item in evidence_items:
        if str(item.get("url", "")).endswith(url_suffix):
            payload = item.get("_payload")
            if isinstance(payload, dict) and isinstance(payload.get("data"), list):
                return [entry for entry in payload["data"] if isinstance(entry, dict)]
            if isinstance(payload, list):
                return [entry for entry in payload if isinstance(entry, dict)]
    return []


def _options_from_payload(payload_items: list[dict], label_key: str, value_key: str) -> list[dict]:
    options = []
    seen = set()
    for item in payload_items:
        label = item.get(label_key)
        value = item.get(value_key)
        if label in (None, "") or value in (None, ""):
            continue
        option_key = (str(label), str(value))
        if option_key in seen:
            continue
        seen.add(option_key)
        options.append({"label": str(label), "value": value})
    return options


def _present_field_labels(fields: list[dict], labels: list[str]) -> list[str]:
    present_labels = {str(field.get("label", "")).strip() for field in fields if str(field.get("label", "")).strip()}
    return [label for label in labels if label in present_labels]


def _action_column_indexes(headers: list[HtmlNode]) -> list[int]:
    indexes = []
    for index, header in enumerate(headers):
        if "操作" in header.text():
            indexes.append(index)
    return indexes


def _extract_row_actions(table: HtmlNode, action_indexes: list[int]) -> list[dict]:
    if not action_indexes:
        return []
    tbody = _find_first(table, lambda node: node.tag == "tbody")
    rows = [child for child in (tbody.children if tbody else table.children) if child.tag == "tr"]
    actions: list[dict] = []
    for row in rows:
        cells = [child for child in row.children if child.tag == "td"]
        for index in action_indexes:
            if index >= len(cells):
                continue
            actions.extend(_actions_from_node(cells[index]))
    return actions


def _actions_from_node(node: HtmlNode) -> list[dict]:
    actions = []
    for action in _find(node, lambda current: current.tag in {"button", "a"} and current.text()):
        actions.append({"text": action.text(), "selector": {"primary": f"{action.tag}:has-text('{action.text()}')"}})
    return actions


def _css_path(node: HtmlNode) -> str:
    parts = []
    current: HtmlNode | None = node
    while current is not None and current.tag != "document":
        parts.append(current.tag)
        current = current.parent
    return " > ".join(reversed(parts))
