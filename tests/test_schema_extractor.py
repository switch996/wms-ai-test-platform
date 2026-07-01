import unittest

from apps.tools.schema_extractor import build_page_schema_from_html, enrich_schema_with_network_evidence, safe_schema_filename


class SchemaExtractorTest(unittest.TestCase):
    def test_extracts_element_ui_page_schema_from_static_html(self):
        html = """
        <html>
          <head><title>入库单列表</title></head>
          <body>
            <nav class="el-breadcrumb">
              <span class="el-breadcrumb__inner">仓配管理</span>
              <span class="el-breadcrumb__inner">入库单</span>
              <span class="el-breadcrumb__inner">入库单列表</span>
            </nav>
            <form class="el-form">
              <label for="receivingCode">入库单号</label>
              <input id="receivingCode" name="receivingCode" placeholder="请输入入库单号" data-testid="receivingCode" />
              <label>单据状态</label>
              <select name="status" aria-label="单据状态">
                <option value="">全部</option>
                <option value="PENDING">待审核</option>
              </select>
            </form>
            <div class="toolbar">
              <button class="el-button el-button--primary">新增入库单</button>
              <button class="el-button">导出</button>
              <button class="el-button el-button--danger">删除</button>
            </div>
            <div class="el-tabs">
              <div class="el-tabs__item is-active">全部</div>
              <div class="el-tabs__item">待审核</div>
            </div>
            <div class="el-table">
              <table>
                <thead>
                  <tr>
                    <th data-prop="receivingCode">入库单号</th>
                    <th data-prop="status">单据状态</th>
                    <th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>RK001</td>
                    <td>待审核</td>
                    <td><button>详情</button><a>编辑</a></td>
                  </tr>
                </tbody>
              </table>
            </div>
            <div class="el-pagination">
              <select>
                <option value="10">10条/页</option>
                <option value="20">20条/页</option>
              </select>
            </div>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="WMS",
            route="/warehouse/inbound/list",
            url="http://uat.wms.example.com/#/warehouse/inbound/list",
            menu_path=["仓配管理", "入库单", "入库单列表"],
        )

        self.assertEqual(schema["title"], "入库单列表")
        self.assertEqual([field["label"] for field in schema["searchForm"]["fields"]], ["入库单号", "单据状态"])
        self.assertEqual(schema["searchForm"]["fields"][0]["selector"]["primary"], "[data-testid='receivingCode']")
        self.assertEqual(
            schema["searchForm"]["fields"][1]["options"],
            [
                {"label": "全部", "value": ""},
                {"label": "待审核", "value": "PENDING"},
            ],
        )
        self.assertEqual([button["text"] for button in schema["toolbar"]], ["新增入库单", "导出", "删除"])
        self.assertTrue(schema["toolbar"][2]["danger"])
        self.assertEqual([column["title"] for column in schema["table"]["columns"]], ["入库单号", "单据状态", "操作"])
        self.assertEqual(
            schema["table"]["rowActions"],
            [
                {"text": "详情", "selector": {"primary": "button:has-text('详情')"}},
                {"text": "编辑", "selector": {"primary": "a:has-text('编辑')"}},
            ],
        )
        self.assertEqual(
            schema["table"]["pagination"],
            {
                "exists": True,
                "selector": ".el-pagination",
                "sizes": [10, 20],
            },
        )
        self.assertEqual([tab["text"] for tab in schema["tabs"]], ["全部", "待审核"])
        self.assertTrue(schema["tabs"][0]["active"])
        self.assertEqual(schema["rawAnchors"]["uniqueIds"], ["receivingCode"])
        self.assertEqual(schema["rawAnchors"]["dataTestIds"], ["receivingCode"])

    def test_safe_schema_filename_keeps_chinese_and_normalizes_unsafe_chars(self):
        filename = safe_schema_filename(
            ["仓配管理", "入库单"],
            "/warehouse/inbound:list?x=1",
            max_length=80,
        )

        self.assertTrue(filename.startswith("仓配管理__入库单__warehouse_inbound_list_x=1"))
        self.assertTrue(filename.endswith(".json"))
        self.assertNotIn("/", filename)
        self.assertNotIn(":", filename)
        self.assertNotIn("?", filename)

    def test_extracts_complex_form_controls_from_static_html(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <label for="createdRange">创建时间</label>
              <input id="createdRange" name="createdRange" class="el-range-input" data-testid="createdRange" />
              <label for="ownerIds">货主</label>
              <select id="ownerIds" name="ownerIds" multiple>
                <option value="1">货主A</option>
                <option value="2">货主B</option>
              </select>
              <label for="attachment">附件</label>
              <input id="attachment" name="attachment" type="file" />
              <label for="skuTree">SKU分类</label>
              <div id="skuTree" name="skuTree" class="el-tree" role="tree"></div>
            </form>
            <div class="toolbar">
              <button class="el-button">下载模板</button>
              <a class="el-button" download href="/template.xlsx">下载结果</a>
            </div>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="WMS",
            route="/warehouse/import",
            url="http://uat.wms.example.com/#/warehouse/import",
            menu_path=["仓配管理", "导入"],
        )

        fields = {field["name"]: field for field in schema["searchForm"]["fields"]}
        self.assertEqual(fields["createdRange"]["type"], "date_range")
        self.assertEqual(fields["ownerIds"]["type"], "multi_select")
        self.assertEqual(fields["attachment"]["type"], "upload")
        self.assertEqual(fields["skuTree"]["type"], "tree")
        self.assertEqual(
            fields["ownerIds"]["options"],
            [{"label": "货主A", "value": "1"}, {"label": "货主B", "value": "2"}],
        )
        self.assertEqual(
            [button["text"] for button in schema["toolbar"]],
            ["下载模板", "下载结果"],
        )
        self.assertEqual(schema["toolbar"][0]["kind"], "download")
        self.assertEqual(schema["toolbar"][1]["kind"], "download")

    def test_extracts_business_radio_group_from_form_item(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="el-form-item">
                <label class="el-form-item__label">物流业务类型</label>
                <div class="el-radio-group">
                  <label class="el-radio-button is-active">
                    <input class="el-radio-button__original-radio" type="radio" name="logisticsBusinessType" value="0" checked />
                    <span class="el-radio-button__inner">仓配一体</span>
                  </label>
                  <label class="el-radio-button">
                    <input class="el-radio-button__original-radio" type="radio" name="logisticsBusinessType" value="1" />
                    <span class="el-radio-button__inner">客户物流(自提)</span>
                  </label>
                </div>
              </div>
            </form>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/order/order/create",
            url="http://oms.example.com/order/order/create",
            menu_path=["新增订单"],
        )

        self.assertEqual(
            schema["searchForm"]["fields"],
            [
                {
                    "label": "物流业务类型",
                    "name": "logisticsBusinessType",
                    "type": "radio_group",
                    "placeholder": "",
                    "required": False,
                    "selector": {"primary": "input[name='logisticsBusinessType'][type='radio']", "fragile": True},
                    "options": [
                        {"label": "仓配一体", "value": "0"},
                        {"label": "客户物流(自提)", "value": "1"},
                    ],
                }
            ],
        )

    def test_extracts_business_button_group_from_form_item(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="el-form-item" role="group">
                <div class="el-form-item__label">出库类型</div>
                <div class="el-button-group">
                  <button type="button" class="el-button el-button--default active"><span>良品出库</span></button>
                  <button type="button" class="el-button el-button--default"><span>不良品出库</span></button>
                </div>
              </div>
            </form>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/order/order/create-destruction-order",
            url="http://oms.example.com/order/order/create-destruction-order",
            menu_path=["新增销毁订单"],
        )

        self.assertEqual(
            schema["searchForm"]["fields"],
            [
                {
                    "label": "出库类型",
                    "name": "出库类型",
                    "type": "button_group",
                    "placeholder": "",
                    "required": False,
                    "selector": {"primary": ".el-button-group", "fragile": True},
                    "options": [
                        {"label": "良品出库", "value": "良品出库"},
                        {"label": "不良品出库", "value": "不良品出库"},
                    ],
                }
            ],
        )

    def test_extracts_button_group_name_from_options_when_label_is_blank_placeholder(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="el-form-item" role="group" aria-labelledby="el-id-1" style="width: 100%;">
                <div id="el-id-1" class="el-form-item__label">&nbsp;</div>
                <div class="el-form-item__content">
                  <div class="el-button-group">
                    <button type="button" class="el-button el-button--default active"><span>本系统发货订单</span></button>
                    <button type="button" class="el-button el-button--default"><span>第三方发货订单</span></button>
                  </div>
                </div>
              </div>
            </form>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/order/return/create",
            url="http://oms.example.com/order/return/create",
            menu_path=["创建退件"],
        )

        self.assertEqual(
            schema["searchForm"]["fields"],
            [
                {
                    "label": "本系统发货订单/第三方发货订单",
                    "name": "本系统发货订单|第三方发货订单",
                    "type": "button_group",
                    "placeholder": "",
                    "required": False,
                    "selector": {"primary": ".el-button-group", "fragile": True},
                    "options": [
                        {"label": "本系统发货订单", "value": "本系统发货订单"},
                        {"label": "第三方发货订单", "value": "第三方发货订单"},
                    ],
                }
            ],
        )

    def test_extract_title_prefers_visible_page_heading_over_site_title(self):
        html = """
        <html>
          <head><title>WTS 客户中心</title></head>
          <body>
            <div class="app-main">
              <section class="page-header">
                <h2>订单列表</h2>
              </section>
              <form class="el-form">
                <label for="keyword">单号</label>
                <input id="keyword" name="keyword" />
              </form>
            </div>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/order/order-list/list",
            url="http://oms.example.com/order/order-list/list",
            menu_path=["出库单管理", "出库管理", "订单列表"],
        )

        self.assertEqual(schema["title"], "订单列表")

    def test_extract_title_falls_back_to_menu_path_when_document_title_is_site_name(self):
        html = """
        <html>
          <head><title>WTS 客户中心</title></head>
          <body>
            <div class="app-main">
              <form class="el-form">
                <label for="keyword">单号</label>
                <input id="keyword" name="keyword" />
              </form>
            </div>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/order/order-list/list",
            url="http://oms.example.com/order/order-list/list",
            menu_path=["出库单管理", "出库管理", "订单列表"],
        )

        self.assertEqual(schema["title"], "订单列表")

    def test_extract_modals_ignores_empty_dialog_and_date_picker_panel(self):
        html = """
        <html>
          <body>
            <div class="el-dialog" style="display: block;">
              <div class="el-dialog__body">任务中心</div>
            </div>
            <div class="el-dialog" style="display: block;"></div>
            <div class="el-picker-panel" role="dialog" style="display: block;">
              <div>今天 昨天 2026 年 6 月</div>
            </div>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/order/order-list/list",
            url="http://oms.example.com/order/order-list/list",
            menu_path=["出库单管理", "出库管理", "订单列表"],
        )

        self.assertEqual(
            schema["modals"],
            [
                {
                    "title": "任务中心",
                    "selector": {"primary": ".el-dialog"},
                }
            ],
        )

    def test_extract_ignores_radio_overlay_and_search_form_buttons_on_list_page(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="el-form-item">
                <label class="el-form-item__label" for="sku">SKU</label>
                <input id="sku" name="sku" />
              </div>
              <div class="el-form-item">
                <label class="el-form-item__label">业务类型</label>
                <label><input type="radio" name="bizType" value="TOC" />TOC</label>
                <label><input type="radio" name="bizType" value="TOB" />TOB</label>
              </div>
              <input type="hidden" name="token" value="abc" />
              <button class="el-button el-button--primary">查询</button>
              <button class="el-button">重置</button>
            </form>
            <div class="toolbar">
              <button class="el-button el-button--primary">新增</button>
              <button class="el-button">导出</button>
            </div>
            <div class="el-table">
              <table>
                <thead>
                  <tr><th>SKU</th><th>操作</th></tr>
                </thead>
                <tbody>
                  <tr><td>A001</td><td><button>详情</button></td></tr>
                </tbody>
              </table>
            </div>
            <div class="el-popper">
              <button class="el-button">搜索</button>
              <button class="el-button">关闭</button>
            </div>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/order/list",
            url="http://oms.example.com/order/list",
            menu_path=["订单管理", "订单列表"],
        )

        self.assertEqual(
            [field["name"] for field in schema["searchForm"]["fields"]],
            ["sku"],
        )
        self.assertEqual(
            [button["text"] for button in schema["toolbar"]],
            ["新增", "导出"],
        )
        self.assertEqual(
            schema["table"]["rowActions"],
            [{"text": "详情", "selector": {"primary": "button:has-text('详情')"}}],
        )

    def test_extracts_el_upload_container_as_upload_field(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="el-form-item">
                <label class="el-form-item__label">附件</label>
                <div id="attachmentUpload" name="attachmentUpload" class="el-upload"></div>
              </div>
            </form>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/attachment/upload",
            url="http://oms.example.com/attachment/upload",
            menu_path=["附件上传"],
        )

        self.assertEqual(
            schema["searchForm"]["fields"],
            [
                {
                    "label": "附件",
                    "name": "attachmentUpload",
                    "type": "upload",
                    "placeholder": "",
                    "required": False,
                    "selector": {"primary": "#attachmentUpload"},
                }
            ],
        )

    def test_extracts_upload_input_label_from_visible_upload_container_text(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="el-form-item el-form-item--label-top">
                <div class="el-form-item__content">
                  <div class="base_upload">
                    <div class="el-upload el-upload--text">
                      <span>上传文件</span>
                      <input class="el-upload__input" name="file" type="file" />
                    </div>
                  </div>
                </div>
              </div>
            </form>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/receiving/receiving/create",
            url="http://oms.example.com/receiving/receiving/create",
            menu_path=["新增入库单"],
        )

        self.assertEqual(
            schema["searchForm"]["fields"],
            [
                {
                    "label": "上传文件",
                    "name": "file",
                    "type": "upload",
                    "placeholder": "",
                    "required": False,
                    "selector": {"primary": "input[type='file'][name='file']"},
                }
            ],
        )

    def test_extracts_upload_input_label_from_visible_upload_container_text(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="el-form-item el-form-item--label-top">
                <div class="el-form-item__content">
                  <div class="base_upload">
                    <div class="el-upload el-upload--text">
                      <span>上传文件</span>
                      <input class="el-upload__input" name="file" type="file" />
                    </div>
                  </div>
                </div>
              </div>
            </form>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/receiving/receiving/create",
            url="http://oms.example.com/receiving/receiving/create",
            menu_path=["新增入库单"],
        )

        self.assertEqual(
            schema["searchForm"]["fields"],
            [
                {
                    "label": "上传文件",
                    "name": "file",
                    "type": "upload",
                    "placeholder": "",
                    "required": False,
                    "selector": {"primary": "input[type='file'][name='file']"},
                }
            ],
        )

    def test_extracts_upload_label_from_page_card_header(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="page_card">
                <div class="hf_header">
                  <div class="hf_header_title">商品图片</div>
                </div>
                <div class="el-form-item">
                  <div class="el-form-item__content">
                    <div>支持JPG、JPEG、PNG、BMP格式，单个文件大小不超过5MB</div>
                    <div class="el-upload el-upload--picture-card">
                      <input class="el-upload__input" name="file" multiple accept=".jpg,.jpeg,.png,.bmp" type="file" />
                    </div>
                  </div>
                </div>
              </div>
            </form>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/product/product/create",
            url="http://oms.example.com/product/product/create",
            menu_path=["新增商品"],
        )

        upload = next(field for field in schema["searchForm"]["fields"] if field["type"] == "upload")
        self.assertEqual(upload["label"], "商品图片")
        self.assertEqual(upload["name"], "file")

    def test_extracts_number_range_as_single_field_from_composite_control(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="common_form_in_item common_form_item_simple">
                <div class="hf_number_range common_form_input_normal">
                  <div class="hf_prepend_label">
                    <div class="el-select hf_number_range_select">
                      <div class="el-select__selection">可售</div>
                    </div>
                  </div>
                  <div class="hf_number_range_main">
                    <div class="el-input-number is-without-controls is-center hf_number_range_input hf_number_range_start">
                      <div class="el-input">
                        <div class="el-input__wrapper">
                          <input id="saleStart" class="el-input__inner" type="number" />
                        </div>
                      </div>
                    </div>
                    <div class="flex_center">-></div>
                    <div class="el-input-number is-without-controls is-center hf_number_range_input hf_number_range_end">
                      <div class="el-input">
                        <div class="el-input__wrapper">
                          <input id="saleEnd" class="el-input__inner" type="number" />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </form>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="WMS",
            route="/warehouse/inventory/stockOverviewListTOC",
            url="http://wms.example.com/warehouse/inventory/stockOverviewListTOC",
            menu_path=["TOC库存"],
        )

        self.assertEqual(
            schema["searchForm"]["fields"],
            [
                {
                    "label": "可售",
                    "name": "saleStart",
                    "type": "number_range",
                    "placeholder": "",
                    "required": False,
                    "selector": {"primary": "#saleStart"},
                }
            ],
        )

    def test_extracts_number_range_as_single_field_from_composite_control(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="common_form_in_item common_form_item_simple">
                <div class="hf_number_range common_form_input_normal">
                  <div class="hf_prepend_label">
                    <div class="el-select hf_number_range_select">
                      <div class="el-select__selection">可售</div>
                    </div>
                  </div>
                  <div class="hf_number_range_main">
                    <div class="el-input-number is-without-controls is-center hf_number_range_input hf_number_range_start">
                      <div class="el-input">
                        <div class="el-input__wrapper">
                          <input id="saleStart" class="el-input__inner" type="number" />
                        </div>
                      </div>
                    </div>
                    <div class="flex_center">-></div>
                    <div class="el-input-number is-without-controls is-center hf_number_range_input hf_number_range_end">
                      <div class="el-input">
                        <div class="el-input__wrapper">
                          <input id="saleEnd" class="el-input__inner" type="number" />
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </form>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="WMS",
            route="/warehouse/inventory/stockOverviewListTOC",
            url="http://wms.example.com/warehouse/inventory/stockOverviewListTOC",
            menu_path=["TOC库存"],
        )

        self.assertEqual(
            schema["searchForm"]["fields"],
            [
                {
                    "label": "可售",
                    "name": "saleStart",
                    "type": "number_range",
                    "placeholder": "",
                    "required": False,
                    "selector": {"primary": "#saleStart"},
                }
            ],
        )

    def test_extracts_element_plus_date_range_as_single_field(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="common_form_item common_form_in_item common_form_item_simple" label="创建时间">
                <div class="hf_select_date common_form_input_large2">
                  <div class="hf_prepend_label">
                    <div class="el-select" style="width: 150px;">
                      <div class="el-select__selection">
                        <div class="el-select__selected-item el-select__placeholder"><span>创建时间</span></div>
                      </div>
                    </div>
                  </div>
                  <div class="el-date-editor el-date-editor--daterange el-input__wrapper el-range-editor">
                    <input placeholder="开始日期" class="el-range-input" id="createdStart" name="createdAtStart" />
                    <div class="flex_center input_icon arrow_icon"></div>
                    <input placeholder="结束日期" class="el-range-input" />
                  </div>
                </div>
              </div>
            </form>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/order/order-list/list",
            url="http://oms.example.com/order/order-list/list",
            menu_path=["订单列表"],
        )

        self.assertEqual(
            schema["searchForm"]["fields"],
            [
                {
                    "label": "创建时间",
                    "name": "createdAtStart",
                    "type": "date_range",
                    "placeholder": "",
                    "required": False,
                    "selector": {"primary": "#createdStart"},
                }
            ],
        )

    def test_extracts_element_plus_date_range_with_tooltip_trigger_class(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="common_form_item common_form_in_item common_form_item_simple" label="创建时间">
                <div class="hf_select_date common_form_input_large2">
                  <div class="el-date-editor el-date-editor--daterange el-input__wrapper el-range-editor el-tooltip__trigger">
                    <input placeholder="开始日期" class="el-range-input" id="createdStart" name="createdAtStart" />
                    <div class="flex_center input_icon arrow_icon"></div>
                    <input placeholder="结束日期" class="el-range-input" />
                  </div>
                </div>
              </div>
            </form>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/order/order-list/list",
            url="http://oms.example.com/order/order-list/list",
            menu_path=["订单列表"],
        )

        self.assertEqual(
            schema["searchForm"]["fields"],
            [
                {
                    "label": "创建时间",
                    "name": "createdAtStart",
                    "type": "date_range",
                    "placeholder": "",
                    "required": False,
                    "selector": {"primary": "#createdStart"},
                }
            ],
        )

    def test_extract_prefers_placeholder_over_counter_style_sibling_label(self):
        html = """
        <html>
          <body>
            <form class="el-form">
              <div class="status-summary">
                <label>上架完成(28)</label>
              </div>
              <div class="field-wrap">
                <input id="keyword" name="keyword" placeholder="模糊查询" />
              </div>
            </form>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/receiving/list",
            url="http://oms.example.com/receiving/list",
            menu_path=["入库单列表"],
        )

        self.assertEqual(
            schema["searchForm"]["fields"][0]["label"],
            "模糊查询",
        )

    def test_extracts_row_actions_only_from_operation_column(self):
        html = """
        <html>
          <body>
            <div class="el-table">
              <table>
                <thead>
                  <tr>
                    <th>商品编码</th>
                    <th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><a>FD-002</a></td>
                    <td><button>详情</button><button>编辑</button></td>
                  </tr>
                </tbody>
              </table>
            </div>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/product/list",
            url="http://oms.example.com/product/list",
            menu_path=["商品列表"],
        )

        self.assertEqual(
            schema["table"]["rowActions"],
            [
                {"text": "详情", "selector": {"primary": "button:has-text('详情')"}},
                {"text": "编辑", "selector": {"primary": "button:has-text('编辑')"}},
            ],
        )

    def test_extracts_row_actions_with_blank_leading_table_column(self):
        html = """
        <html>
          <body>
            <div class="el-table">
              <table>
                <thead>
                  <tr>
                    <th><div class="cell"></div></th>
                    <th>NO.</th>
                    <th>订单费用</th>
                    <th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><i class="el-icon"></i></td>
                    <td>1</td>
                    <td><a class="el-link"><span>详情</span></a></td>
                    <td>
                      <div class="button_area">
                        <button class="el-button el-button--primary is-link"><span>复制</span></button>
                        <button class="el-button el-button--primary is-link"><span>补传附件</span></button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/order/order-list/list",
            url="http://oms.example.com/order/order-list/list",
            menu_path=["订单列表"],
        )

        self.assertEqual(
            [column["title"] for column in schema["table"]["columns"]],
            ["NO.", "订单费用", "操作"],
        )
        self.assertEqual(
            schema["table"]["rowActions"],
            [
                {"text": "复制", "selector": {"primary": "button:has-text('复制')"}},
                {"text": "补传附件", "selector": {"primary": "button:has-text('补传附件')"}},
            ],
        )

    def test_does_not_extract_row_actions_without_action_column(self):
        html = """
        <html>
          <body>
            <div class="el-table">
              <table>
                <thead>
                  <tr>
                    <th>商品编码</th>
                    <th>可售</th>
                    <th>时间</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><a>TEST-SKU-001</a></td>
                    <td><button>100</button></td>
                    <td>2026-06-30</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="WMS",
            route="/warehouse/inventory/stockOverviewListTOC",
            url="http://wms.example.com/warehouse/inventory/stockOverviewListTOC",
            menu_path=["TOC库存"],
        )

        self.assertEqual(schema["table"]["rowActions"], [])

    def test_extracts_standalone_upload_field_without_form(self):
        html = """
        <html>
          <body>
            <div class="page-main">
              <a href="/template.xlsx">下载模板</a>
              <div class="el-upload el-upload--text is-drag">
                <div class="el-upload-dragger">
                  <span>拖拽文件到此</span>
                </div>
                <input class="el-upload__input" name="file" accept=".xls,.xlsx" type="file" />
              </div>
            </div>
          </body>
        </html>
        """

        schema = build_page_schema_from_html(
            html,
            system="OMS",
            route="/product/product/upload",
            url="http://oms.example.com/product/product/upload",
            menu_path=["导入商品"],
        )

        self.assertEqual(
            schema["searchForm"]["fields"],
            [
                {
                    "label": "file",
                    "name": "file",
                    "type": "upload",
                    "placeholder": "",
                    "required": False,
                    "selector": {"primary": "input[type='file'][name='file']"},
                }
            ],
        )

    def test_enrichs_select_options_from_direct_network_evidence(self):
        schema = {
            "searchForm": {
                "fields": [
                    {"label": "发货仓库", "name": "warehouseId", "type": "select", "selector": {"primary": "#warehouse"}},
                    {"label": "销售平台", "name": "platformCode", "type": "select", "selector": {"primary": "#platform"}},
                    {"label": "国家/地区", "name": "countryCode", "type": "select", "selector": {"primary": "#country"}},
                ]
            }
        }
        evidence = [
            {
                "url": "http://example.com/wms/front/warehouse/get_list",
                "_payload": {
                    "data": [
                        {"warehouseId": 1, "warehouseName": "深圳仓"},
                        {"warehouseId": 2, "warehouseName": "义乌仓"},
                    ]
                },
            },
            {
                "url": "http://example.com/wms/front/platform/get_list",
                "_payload": {
                    "data": [
                        {"platformCode": "AMZ", "platformName": "Amazon"},
                        {"platformCode": "TT", "platformName": "TikTok"},
                    ]
                },
            },
            {
                "url": "http://example.com/wms/front/country/get_list",
                "_payload": {
                    "data": [
                        {"countryCode": "US", "countryName": "美国"},
                        {"countryCode": "GB", "countryName": "英国"},
                    ]
                },
            },
        ]

        enrich_schema_with_network_evidence(schema, evidence)

        fields = {field["label"]: field for field in schema["searchForm"]["fields"]}
        self.assertEqual(
            fields["发货仓库"]["options"],
            [{"label": "深圳仓", "value": 1}, {"label": "义乌仓", "value": 2}],
        )
        self.assertEqual(
            fields["销售平台"]["options"],
            [{"label": "Amazon", "value": "AMZ"}, {"label": "TikTok", "value": "TT"}],
        )
        self.assertEqual(
            fields["国家/地区"]["options"],
            [{"label": "美国", "value": "US"}, {"label": "英国", "value": "GB"}],
        )
        self.assertEqual(fields["发货仓库"]["optionsSource"]["urlSuffix"], "/wms/front/warehouse/get_list")

    def test_enrichs_shipping_method_as_dynamic_source_without_guessing_static_options(self):
        schema = {
            "searchForm": {
                "fields": [
                    {"label": "发货仓库", "name": "warehouseId", "type": "select", "selector": {"primary": "#warehouse"}},
                    {"label": "物流产品", "name": "shippingMethod", "type": "select", "selector": {"primary": "#shippingMethod"}},
                ]
            }
        }
        evidence = [
            {
                "url": "http://example.com/wms/front/warehouse/get_list",
                "_payload": {
                    "data": [
                        {"warehouseId": 1, "warehouseCode": "WTS91710A", "warehouseName": "美西1号仓"},
                    ]
                },
            },
            {
                "url": "http://example.com/wms/front/shipping_method/get_list",
                "_payload": {
                    "data": [
                        {
                            "smId": 12,
                            "smCode": "TEST_CHANNEL",
                            "smNameCn": "测试渠道",
                            "smName": "TEST CHANNEL",
                            "warehouseCodeList": ["WTS91710A"],
                            "warehouseIdList": [1],
                            "logisticsBusinessType": 0,
                            "orderBusinessType": 0,
                        }
                    ]
                },
            },
        ]

        enrich_schema_with_network_evidence(schema, evidence)

        fields = {field["label"]: field for field in schema["searchForm"]["fields"]}
        self.assertNotIn("options", fields["物流产品"])
        self.assertEqual(
            fields["物流产品"]["optionsSource"],
            {
                "type": "network",
                "mode": "dynamic",
                "urlSuffix": "/wms/front/shipping_method/get_list",
                "labelTemplate": "[{smCode}]{smNameCn}",
                "valueKey": "smCode",
                "dependsOn": ["发货仓库"],
                "filters": ["warehouseCodeList", "warehouseIdList", "logisticsBusinessType", "orderBusinessType"],
            },
        )

    def test_enrichs_shipping_method_depends_on_only_fields_present_in_current_schema(self):
        schema = {
            "searchForm": {
                "fields": [
                    {"label": "发货仓库", "name": "warehouseId", "type": "select", "selector": {"primary": "#warehouse"}},
                    {"label": "物流业务类型", "name": "logisticsBusinessType", "type": "radio_group", "selector": {"primary": "#logisticsBusinessType"}},
                    {"label": "物流产品", "name": "shippingMethod", "type": "select", "selector": {"primary": "#shippingMethod"}},
                ]
            }
        }
        evidence = [
            {
                "url": "http://example.com/wms/front/shipping_method/get_list",
                "_payload": {
                    "data": [
                        {
                            "smId": 12,
                            "smCode": "TEST_CHANNEL",
                            "smNameCn": "测试渠道",
                            "smName": "TEST CHANNEL",
                            "warehouseCodeList": ["WTS91710A"],
                            "warehouseIdList": [1],
                            "logisticsBusinessType": 0,
                            "orderBusinessType": 0,
                        }
                    ]
                },
            },
        ]

        enrich_schema_with_network_evidence(schema, evidence)

        fields = {field["label"]: field for field in schema["searchForm"]["fields"]}
        self.assertEqual(
            fields["物流产品"]["optionsSource"]["dependsOn"],
            ["发货仓库", "物流业务类型"],
        )
