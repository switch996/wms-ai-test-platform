# WMS 操作手册 \- 基础配置篇

## 版本修订记录

|版本号|内容|修订人|修订时间|备注|
|---|---|---|---|---|
|V0\.1|新建文档|@陈邦明|2026\-06\-12|第一版|

## 前言

### 文档目的与适用范围

本手册旨在为使用本仓储订单管理系统（WMS）的所有角色提供全面、准确的系统配置指引，帮助仓库操作人员和业务部门快速了解系统功能、掌握核心业务流程、规范操作步骤。

适用范围：

- 本手册适用于所有使用 WMS 的业务部门和系统操作人员。

- 文档所描述的功能基于 WMS V0\.1 版本，后续版本如有功能变更，将以补充说明或新版本手册为准。

- 涵盖的功能范围包括：账号权限、包材耗材、基础数据、仓库配置、财务结算、报价配置及数据分析等完整业务模块。

### 读者对象

本手册按角色分类，每个角色可重点关注对应的章节，快速获取所需信息：

|角色|主要负责的业务|建议优先阅读章节|
|---|---|---|
|运营人员|订单审核、促销活动、商品上下架、数据分析||
|客服人员|客户咨询、售后处理、订单修改||
|财务人员|对账、退款审批、成本核算||
|系统管理员|用户权限、系统配置、渠道对接、日志审计||

### 术语与缩略语（如OMS、SKU、周转率等）

为便于理解，以下列出本手册中常用的专业术语及缩略语的解释：

|**术语/缩略语**|**全称 / 解释**|
|---|---|
|**OMS**|Order Management System，订单管理系统，用于集中管理多渠道订单的全生命周期。|
|**SKU**|Stock Keeping Unit，库存量单位，用于标识商品的唯一库存编码（如颜色、尺码组合）。|
|**退件单**|客户申请退款、退货或换货后系统自动或手动创建的工单。|
|**拦截**|系统根据规则自动标记不可发的订单，需人工审核确认。|
|**API**|Application Programming Interface，应用程序接口，用于不同系统间的数据通信。|

### 系统环境与浏览器要求

**操作系统**

- Windows 10 / Windows 11（64位）

- macOS 10\.15 及以上（不支持打印控件安装）

- 兼容 Linux 常见发行版（需自备浏览器）

**浏览器要求**（推荐使用最新稳定版）

- **首选**：Google Chrome 最新版

- **备选**：Microsoft Edge 最新版、Firefox 最新版

## 系统功能介绍

### 账号权限

#### 用户中心

本指南将向您展示如何在系统中查询、添加新账号以及管理现有用户的权限。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MTQ2YzA2NjIxMmExOTYzYzg4OWNjNWE3YTRjZGU2YWFfNGYyM2QwNDVkZGExODZhYmY0OTE5ZDljYmQ5YjY0NjlfSUQ6NzY1MTUxNTcxNjIzNjE4NDgxOV8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

**【查找特定用户】**

当您需要快速定位某个具体用户时，可以使用顶部的搜索功能。

1. 在页面顶部的搜索栏中，输入您要查找的信息，您可以输入**用户帐号**、**用户姓名**或**英文名**。

2. 点击紫色的 **查询** 按钮来搜索符合条件的用户。

3. 如果需要清除当前的搜索条件，请点击灰色的 **重置** 按钮。

**【添加新用户】**

1. 在搜索区域下方，点击紫色的 **添加** 按钮。

2. 在弹出的“添加”窗口中，填写新用户的相关信息。请注意，带有红色星号（\*）的为必填项：

    - **必填信息**：输入“用户帐号”（最多20字）、“用户姓名”（最多50字）、“英文名”（最多50字），并在下拉菜单中选择“状态”和“角色”。

    - **选填信息**：您可以根据需要设置“用户密码”，或填写“邮箱”（最多100字）、“联系电话”、“手机号码”（最多20字）、“备注”（最多200字）以及在下拉菜单中选择“绑定仓库”。

3. 信息填写确认无误后，点击紫色的 **确认** 按钮完成添加。如果您想放弃添加，可以点击白色的 **关闭** 按钮或右上角的关闭图标。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=NTJmYjc5MDYzNzJlODdjZDE4ZTdmZjJiYmM3MjA3N2NfZjRmNDE1MDVhYTE0MmMzNjk0N2MxNmM4NTM5MjI3OTZfSUQ6NzY1MTUxNTc5MDIyMzU3NjI4MV8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

**管理和编辑用户**

在下方的用户列表中，您可以直观地查看每个用户的“用户状态”、“系统角色”以及他们“绑定仓库”的情况。

编辑用户信息或权限

1. 在列表中找到您需要操作的用户。

2. 在该用户所在行的最右侧“操作”列中，您可以点击蓝色的 **编辑** 按钮来修改该用户的基本信息。

3. 您也可以点击蓝色的 **权限** 按钮来调整该用户的系统权限。这里配置的 **权限** 会和添加用户时配置的权限组叠加，可以用来给指定用户临时补充权限组未涵盖的权限。

**权限管理** 用于添加权限项目，不建议自行调整，避免引起系统权限异常。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=N2EzYWNjOTFiODZkMzNkNmZkMTA5MjExZmYyOTJlNjRfMTg1MzQ0NWIwNGJjYWIyY2FkODAxYmMyMzhhZmJkMjVfSUQ6NzY1MTUyODkyNTUzNzA3ODUxN18xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

**角色管理** 用于提前给仓库配置不同岗位角色权限使用，

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=M2M5NTgzZWY1NDg3MDc4NWE3ZTMzODY1OTVkYjkyNjVfNjdjYTUzOWNkYzlhMzVkNzFmNjczMWQxMDFjZGUwZTFfSUQ6NzY1MTUyODk5MDA2MzI1MDY2NV8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

### 菜单管理

本指南将向您展示如何在系统中查找、添加、编辑和删除菜单。

**在您开始之前**

- 确保您已登录并进入“用户中心”下的“菜单管理”页面。

- 菜单的删除和修改可能会直接影响系统功能入口的显示，请谨慎操作。

#### 分步操作指南

#### 查找现有菜单

如果您需要寻找特定的菜单项，可以使用顶部的搜索功能：

1. 在“菜单标题”或“英文标题”输入框中，输入您要查找的名称。

2. （可选）点击包含“全部”字样的下拉列表，选择特定的系统范围。

3. 点击紫色的“查询”按钮查看过滤后的结果。

4. 如果需要重新开始搜索，点击灰色的“重置”按钮即可清空搜索条件。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZTJjODJjOGQzODgzZDgxNzA0Y2M0MmM0YWI3ZDY2MDhfZjFjYzk1MDQyM2ExYzBmZDc2MmYwZGViOTdlZTFiZThfSUQ6NzY1MTUzNjAyNjg5MzA5Mzg1N18xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

#### 添加新菜单

当需要新增功能入口时，您可以添加新的菜单：

1. 点击搜索区域下方紫色的“添加”按钮。

2. 在弹出的窗口中，填写带红色星号 \(\*\) 的必填项，包括“菜单标题”（最多 50 个字符）和“英文标题”（最多 100 个字符）。

3. 在“系统”下拉菜单中选择该菜单所属的系统。

4. （可选）根据需要填写 Url、样式，并在“排序”中输入数字以决定菜单的显示顺序。

5. 点击紫色的“确认”按钮保存您的设置。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZDAwYWRmYzFkYjFiNDRlNDhhYTU3NzM1OTVlMjVlMTRfNDI1OGUyZWQwNmUyZWU5MjM1Y2FhZGM4MWNmZmRkNzBfSUQ6NzY1MTUzODAzMDMyODkyNTM5MV8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

#### 编辑菜单信息

如果您需要更新现有菜单（例如修改名称或链接）：

1. 在下方的菜单数据列表中找到您想要更新的项。

2. 查看右侧的“操作”列，点击蓝色的“编辑”按钮。

3. 在弹出的“编辑”窗口中，直接修改相应的信息（如菜单标题、英文标题或系统归属等）。

4. 修改完成后，点击“确认”保存更改。

#### 删除菜单或添加子菜单

在右侧的“操作”列中，您还可以执行以下操作：

1. **删除**：点击红色的“删除”按钮，将该菜单从系统中移除。

2. **添加子菜单**：点击蓝色的“添加子菜单”按钮，可为当前所选的主菜单创建一个新的次级菜单。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MzA0YzFlYWYyNDNkODA4ZjhlY2VmNGM1ZTc4M2E2YTJfMzVkZWMwNmU3NDc5OTUxMTAxODljODlkYmM0NWFjNzJfSUQ6NzY1MTUzODA5MDk2MDUzODU4OF8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

#### 常见问题

**为什么我无法保存新菜单？**

- 请检查是否填写了所有带有红色星号 \(\*\) 的必填项。

- 确保输入的内容没有超过右侧提示的字数限制，例如“菜单标题”不能超过 50 个字符。

**填错了信息可以取消吗？**

- 可以的。在“添加”或“编辑”窗口中，点击左下角的“关闭”按钮，或者点击右上角的“X”图标，即可取消当前操作且不保存任何更改。

### 包材与耗材

#### 容器管理

本指南将向您展示如何在 WTS 海外仓系统中添加并注册一个新的容器。

#### 开始之前

- 请确保您已登录系统，并且拥有管理和添加容器的相关操作权限。

**操作步骤**

#### 导航至容器管理

在系统左侧的导航菜单中，找到并点击“容器管理”。该选项位于“包材与耗材”分类下方。

#### 打开添加界面

进入页面后，您会看到当前的容器列表。在列表左上方，点击紫色的“添加”按钮。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=NTU4N2Y1ZTMwNjg2MWIxNDNkMGQ4MmFhODJkYTJlMTFfNzc2MzM2YzY0MWExZTI3MThjOWJmYjBhNDFjNmRiOGZfSUQ6NzY1MTU0MDY3MDgwNTM2MzY3MF8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

#### 填写容器详细信息

此时屏幕中央会弹出一个名为“添加”的窗口。请按照要求填写以下信息：

- **容器号（必填）**：在输入框中输入您要创建的容器编号，字数限制最多为 60 个字符。

- **仓库（必填）**：点击下拉菜单，为该容器选择一个归属仓库。

- **用途（必填）**：点击下拉菜单，选择该容器的指定用途。

- **备注（选填）**：如果您需要记录更多信息（如“测试容器”），可以在此处填写，字数限制最多为 500 个字符。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZGI4NjUzOGRjN2JiYWEzNDVmZDIzZmM5MmQ4N2IxMGZfZDIxZGE0MzliNWFhY2Q1ODVhN2I1NDVlOTFiZjg2YzlfSUQ6NzY1MTU0MDU2ODExNTY3ODE2NV8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

#### 保存设置

信息填写完毕并核对无误后，点击窗口右下角紫色的“保存”按钮即可完成添加。

如果您想放弃添加，请点击旁边的“取消”按钮关闭窗口。

### 容器作业管理

本指南将向您展示如何在“容器作业管理”页面中进行两项常用操作：为物理容器打印标签，以及追踪容器的历史操作日志。

#### 开始之前

- 若要执行打印操作，请确保您的电脑已正确连接并配置了标签打印机。

**操作步骤**

#### 导航至容器作业管理

在系统左侧的导航菜单中，点击“包材与耗材”分类下的“容器作业管理”选项。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MjVlOTMzN2Q3YzVmZGNiNjljY2M0MjFkZWVlYWQ0MGZfOTQxZjUwYTlhYzE2NzhhZTNjNTlkZDY4NTNmMTZhODVfSUQ6NzY1MTU0OTY3MDA0MDk2NDA3MF8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

**查找目标容器**

为了快速找到您需要操作的容器，您可以使用页面顶部的搜索和筛选功能：

- 根据您的需要，设置“状态”（如：空闲、占用）、“用途”、“仓库”或直接输入“容器号”。

- 筛选条件设置完毕后，点击紫色的“查询”按钮，下方的列表将更新为您所需的容器。

找到目标容器后，您可以根据需求执行以下任一操作：

**操作 A：打印容器标签**

1. **选择容器**：在列表中，勾选您需要打印的容器所在行最左侧的复选框。

2. **触发打印**：点击列表左上方的紫色“打印”按钮。

3. **选择尺寸**：此时屏幕中央会弹出“打印”窗口，系统会提示当前“已选择容器1个”。

    - 点击紫色的 **100x100** 或 **100x150** 按钮，选择相应的尺寸并开始打印。

    - 若要放弃打印，请点击白色的“取消”按钮关闭窗口。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=OTg0ZWQ1MDdlYjdmOTRiMGU5MDczODU2NmJkZDBiYjdfYWEyYTc3ZmM0MzYyZWY2ZGI5ZjY2OWQ0MjU5YTA0ZDdfSUQ6NzY1MTU0OTc1NjQ5OTAwNDU5NF8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

**操作 B：查看容器操作日志**

1. **打开日志**：将视线移至目标容器所在行的最右侧，在“操作”列下点击蓝色的“日志”按钮。

2. **查看详情**：在弹出的“日志”窗口中，您可以查看到该容器的所有历史操作记录。这些记录包含：

    - **操作人**：执行该动作的员工姓名。

    - **操作时间**：操作发生的具体日期和时间。

    - **操作内容**：具体执行的动作（如“新增容器”、“占用容器”、“释放容器”）。

    - **IP**：执行操作时使用的网络 IP 地址。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=OWYxM2QzOWJlNjhhNjZjZDg0Yzc5YWEzODg1OWM1NzVfMjU0MjMxNTFjZTk2ZGNhM2FmYTEzOGIzNDNjM2IxNTJfSUQ6NzY1MTU0OTgwOTMxMjg3NzUzNF8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

### 包材管理

本指南将向您展示如何在系统中管理包材（包装材料），包括如何添加新的包材记录、修改现有包材的详细信息，以及为物理包材打印标签。

#### 开始之前

- 请确保您拥有操作“包材管理”模块的相关权限。

- 若要执行打印操作，请确保您的电脑已正确连接并配置了标签打印机。

**操作步骤**

#### 导航至包材管理

在系统左侧的导航菜单中，点击“包材与耗材”分类下的“包材管理”选项卡进入主界面。

- 页面顶部提供了筛选功能，您可以根据“状态”、“包材类型”、“包材编码”或“包材名称”快速查找相关的包材记录，设置好条件后点击“查询”按钮即可。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=YzdmNWVlNjBmYzdiNjJlOTgzM2ExOGI5MGZkODQyYWNfNGU0ZjY4Y2JiZDBkZDE4MDAwZWJmNGY2NGYwODQwNjNfSUQ6NzY1MTU1MTY3NjAxMzQ4MTE3NF8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

根据您的实际需求，您可以执行以下操作：

**操作 A：添加新包材**

1. **打开添加窗口**：在包材列表左上方，点击紫色的“添加”按钮。

2. **填写基本信息**：在弹出的“添加”窗口中，填写以下必填项：

    - **包材编码** 和 **包材名称**：分别输入相应的编码和名称，字数均限制在 50 个字符以内。

    - **包材类型**、**状态** 和 **币别**：点击对应的下拉菜单，选择合适的选项。

3. **填写规格信息**：继续填写该包材的长（CM）、宽（CM）、高（CM）、重量（KG）以及销售价数值。

4. **保存设置**：核对信息无误后，点击右下角紫色的“保存”按钮完成添加。若需放弃，请点击白色的“取消”按钮。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MDIzMWE1OWQxYjA4ZjZiYjlmMDk5MjEzMzg3OWVhNzFfNWI0ODc1NDE1NTQ0YmVmNTVlZWIzMTlhMWU0MDIwODVfSUQ6NzY1MTU1MTc1MzA5NjIwMzIzMl8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

**操作 B：编辑现有包材**

1. **选择编辑对象**：在列表中找到您需要修改的包材记录，在最右侧的“操作”列下点击蓝色的“编辑”按钮。

2. **修改信息**：此时会弹出“编辑”窗口，显示该包材当前的详细信息。您可以更新包材名称、类型、状态、长宽高尺寸、重量、销售价及币别等参数。

**注意**：包材一旦创建，其“包材编码”将处于不可修改状态。

3. **保存修改**：更新完成后，点击右下角紫色的“保存”按钮即可生效。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=NmU5YjZjZDQ2ZjYyNDIzNjNlYTBkMmY5N2Y5OGRlNmFfMmNkYzYxYWJjMzhhN2RjMGRjYmZiOTAyNTNkNTRkNDNfSUQ6NzY1MTU1MTgxMzU3OTQyNzAwN18xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

操作 C：打印包材标签

1. **勾选包材**：在包材列表中，找到您需要打印标签的项目，勾选该行最左侧的复选框。

2. **触发打印**：点击列表左上方的紫色“打印”按钮。

3. **选择尺寸**：系统会弹出“打印”窗口，并提示您当前选中的包材数量（例如：“已选择包材1个”）。

    - 点击紫色的 **100x100** 或 **100x150** 按钮，选择您需要的标签尺寸即可开始打印。

    - 如果您需要终止操作，请点击白色的“取消”按钮。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=NDAzMjZhOTJkNjZjNDk4MTJlNzc2NTc5Y2Y3ODA3MWJfYzg5NDcwYjI4OWIxZDc0ZDAzMGNjNjYwMzRjYTE0OThfSUQ6NzY1MTU1MTg1Mjk3NDcwNTg2OF8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

### 包材台账

本指南将向您展示如何在“包材台账”页面中管理您的包装材料库存。您将学习如何将新的包材入库、手动调整现有库存数量，以及查看包材数量的历史变动记录。

#### 开始之前

请确保您已登录系统并有权访问“包材与耗材”下的“包材台账”模块。

#### 导航与搜索库存

进入“包材台账”页面后，您会看到当前各个仓库的包材库存列表。

- 列表展示了包材的详细库存信息，包括：可用数量、已用数量、尺寸和重量等。

- 您可以使用页面顶部的筛选工具，通过“包材编码”、“仓库”、“数量”范围或“更新时间”来快速查找特定的包材记录。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZDMwMDExZjE5MjdlNjM3NzMwNWYyNTgzNzU5ZGVmOTVfMTljYmE5YTkwMTdjYjhjNzRhNDBiZDM4MWJkZWU4ODVfSUQ6NzY1MTU1MTk5NzEyMTcxMTA1Ml8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

**操作步骤**

**操作 A：包材入库（增加新库存）**

当有新的包材到达仓库时，您需要将其录入系统：

1. **点击入库按钮**：在包材台账列表的左上方，点击紫色的“包材入库”按钮。

2. **填写信息**：屏幕中央会弹出“包材入库”窗口。请填写以下必填信息：

    **仓库**：点击下拉菜单选择包材存放的仓库。

    **包材编码**：输入对应的包材编码（最多 50 个字符）。

    **数量**：输入此次入库的实际数量。

    **备注（选填）**：您可以添加额外的说明信息（最多 500 个字符）。

3. **确认入库**：信息核对无误后，点击右下角紫色的“确定”按钮。若需取消，请点击白色的“取消”按钮。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MjIyMzNlY2YwYzM3Y2YyYzFlMTcxNjkxZWY3YTcxNzhfYjczZTE1OTA2N2E0ZWZlYTM1NWU4OTU0MDgzZTQ1NWRfSUQ6NzY1MTU1MjA3MzA5MjQ2NzkyMV8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

**操作 B：调整库存数量**

如果您在盘点时发现系统显示的库存数量与实际不符，可以通过“调整”功能进行修正：

1. **选择包材**：在列表中找到需要调整的包材，点击该行最右侧“操作”列下的蓝色“调整”按钮。

2. **输入调整结果**：此时会弹出“调整”窗口。

    系统会显示该包材所属的“仓库”、“包材编码”以及“当前数量”供您参考。

    在“调整结果”输入框中，直接填入盘点后的**最终实际数量**。

    您可以在“备注”栏中记录调整的原因（例如：破损报废、盘点更正等）。

3. **保存调整**：点击紫色的“确定”按钮以更新库存。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MDk0MTY2OTRjZWU4NzYwNmU3YzA4N2QyM2JlYjFlYzJfMmY4MzY1NTk4ZmZiNmYyNzgwNDJhNTBiODI4YmFkMDdfSUQ6NzY1MTU1MjExMTU0NzI3MjE3MF8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

**操作 C：查看包材库存日志**

当您需要追溯某个包材数量的增减历史时，可以查看其操作日志：

1. **打开日志**：在列表中找到目标包材，点击最右侧“操作”列下的蓝色“日志”按钮。

2. **查看变动明细**：在弹出的“日志”窗口中，您可以清晰地看到该包材的每一次变动记录。记录包含以下关键信息：

    **变动类型**：例如“入库”或“调整”。

    **操作前/操作后**：变更发生前后的库存数量对比。

    **变化**：具体增加或减少的数量（例如：\+1000 或 \-5）。

    **操作人和操作时间**：执行该变动的员工及具体时间。

3. **关闭窗口**：查看完毕后，点击右下角的“关闭”按钮或右上角的“X”退出日志窗口。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MWIzOTU3NzMxOWJkMzJkNjBmMjBiMjFiZWVkNGMyZTNfNzhjMzM2NWUwOTI5MmVhYmEzMDc4NmY1YTQ5YzY3MDVfSUQ6NzY1MTU1MjE2NDAyMDQ3MjgxNV8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

### 托盘型号

本指南将向您展示如何在系统中管理托盘型号。您将学习如何查找现有托盘、添加新的托盘型号、编辑托盘信息以及更改托盘的启用状态。

#### 查找托盘型号

当您需要查找特定的托盘时，可以使用系统提供的搜索功能：

1. 导航至“托盘型号”页面，您会看到顶部的搜索区域。

2. 在输入框中输入“托盘名称”或“托盘型号”。

3. 点击紫色的“查询”按钮，下方的列表将更新为您搜索的托盘结果。

    - 如果需要清除搜索条件，请点击灰色的“重置”按钮。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=Y2YwYzk3YjNjOWExODkyYWQ5YmU2NTcyNTExZTYzNDNfYTgyZjY2YjA0NmYxOTE3YzNmZmIyNzQ0OGM1MmQzNGJfSUQ6NzY1MTU1MzkxMzA0ODczMDYwM18xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

#### 添加新托盘型号

要将新的托盘规格录入系统，请按照以下步骤操作：

1. 在托盘列表的左上方，点击紫色的“添加”按钮。

2. 屏幕上会弹出“添加”窗口，请依次填写以下必填信息：

    - **托盘名称**：输入该托盘的名称（限制为最多 30 个字符）。

    - **托盘型号**：输入该托盘的型号代码（限制为最多 30 个字符）。

    - **重量**：输入托盘的净重（单位：kg）。

    - **长、宽、高**：分别输入托盘的物理尺寸（单位：cm）。

3. （可选）您可以在“备注”框中补充其他相关信息（限制为最多 100 个字符）。

4. 确认信息无误后，点击紫色的“确认”按钮保存。若需放弃添加，请点击“关闭”按钮。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=YTI3ODZiZWI2YzY5ZmYwOTk0MTdlOTdhMzdkMWIwZjJfNTg5YTNjMzc1N2E3NmVjZDFjNmRlNmY1ZGI2YTM3NTJfSUQ6NzY1MTU1Mzk3NDYyMTIxMTg1NV8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

#### 编辑现有托盘

如果您需要修改已有托盘的尺寸或备注等信息：

1. 在托盘列表中找到需要修改的托盘，点击该行最右侧“操作”列下的蓝色“编辑”按钮。

2. 在弹出的“编辑”窗口中，您可以更新托盘的名称、重量、尺寸以及备注信息。

    - **注意**：托盘型号在创建后将被锁定，显示为灰色，无法再次修改。

3. 修改完成后，点击紫色的“确认”按钮以保存您的更改。



![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=MTlhNjlhNjI3YjYxZGQ1NmFhZjZlMGNlOTg0ZDk4MTBfMzcwMmFiNjI0YTk1YjA2YzcwYjIzZDY0YTMyNDI1NjNfSUQ6NzY1MTU1NDAyNTkzMjU5MDI2MV8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

#### 启用或停用托盘

您可以根据仓库的实际使用情况，控制托盘状态：

1. 在托盘列表中，您可以直观地看到每个托盘当前的“状态”（显示为绿色的“已启用”或红色的“已停用”）。

2. 将视线移至该行最右侧的“操作”列。

    - 如果托盘当前处于“已停用”状态，点击绿色的“启用”按钮即可恢复使用。

    - 如果托盘当前处于“已启用”状态，点击红色的“停用”按钮即可暂停其使用。

## 基础数据

### 客户列表

本文介绍如何在系统中管理客户，包括创建客户、筛选查询、编辑信息、分配仓库与物流产品、调整信用额度等操作。

---

#### 页面概览

进入「客户列表」页面后，您可以看到：

- **顶部筛选栏**：按客户状态、客户代码、邮箱、公司名称、仓库、注册时间等条件筛选客户

- **操作按钮区**：创建、批量分配仓库、批量分配物流产品、导出

- **客户列表**：展示客户代码、客户名称、公司名称、联系信息、账户余额、客户状态、服务代表、注册时间等信息

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=M2U0M2RhMjEzMmYwZTFlNzJhZDkyYjFmZDQyNTM0OTZfYWUwMGY0NzgxYjVjMjQwZjJmYWJkY2ExZGIyNzA2OGZfSUQ6NzY1MTU2MDI0Njg0MjY5MDUzMl8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

---

#### 筛选与查询客户

您可以通过多个条件组合来查找目标客户。

#### 操作步骤

1. 在页面顶部，点击客户状态标签（**全部 / 注册完成 / 未通过审核 / 通过审核 / 停用**）快速按状态筛选。

2. 在「客户代码」输入框中输入客户代码进行精确或模糊查询。

3. 在「邮箱」输入框中输入邮箱地址进行查询。

4. 在「公司名称」输入框中输入公司名称关键词。

5. 点击「仓库」下拉菜单，选择要筛选的仓库。

6. 在「注册时间」栏中设置开始日期和结束日期，筛选指定时间段内注册的客户。

7. 设置完成后，点击 **查询** 按钮执行搜索。

8. 如需清空所有筛选条件，点击 **重置** 按钮。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=NGNlMTQwODU0NmIxMmE4Yjk0YmU5NjIwYmQwM2FjYWRfNjEzNWE4ODkyZDdmYjY4M2QxZTJmZDhkOWNjYWE2MTJfSUQ6NzY1MTgyNDY2NDAxNzQyMzUzOF8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

---

#### 创建客户

**操作步骤**

1. 在客户列表页面，点击左上角的 **创建** 按钮。

2. 在弹出的「创建客户」对话框中，填写以下信息：

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZDgyOTY5YjFiODU1OWIxM2RhM2UwMWU3NWJkMmM3M2JfYTdiOWE1NWI0NTcxMjAzNzNjY2M0ZDIxOGU2ZGI3MWVfSUQ6NzY1MTgyNDgzMTM0ODU3NTQzN18xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

1. 填写完成后，点击 **确认** 按钮完成创建。

2. 如需取消，点击 **关闭** 按钮。

**注意**：带 \* 号的字段为必填项，未填写将无法提交。

#### 编辑客户信息

**操作步骤**

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=NjE2MzIzZWZkYmM0OGQyZGRmYWM5ZjRkNDU0MjFlYjZfN2QzMjA4ODY4ZWVlNWI1ZjQwYzRiNmIzYjAyYzk2ZjhfSUQ6NzY1MTgyNTA3ODI2Nzc3NjIzM18xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

1. 在客户列表中，找到需要编辑的客户。

2. 点击该客户右侧操作栏中的 **编辑** 链接。

3. 在弹出的「编辑客户」对话框中，可修改以下字段： 

    - 客户代码

    - 客户名称

    - 公司名称

    - 币别

    - 邮箱

    - 电话

    - 客户状态（注册完成 / 未通过审核 / 通过审核 / 停用）

4. 修改完成后，点击 **确认** 保存；如需放弃修改，点击 **关闭**。

---

#### 分配代表

为客户分配专属的客服代表和销售代表。

**操作步骤**

1. 在客户列表中，点击目标客户右侧操作栏的 **分配代表** 链接。

2. 在弹出的「分配代表」对话框中： 

    - 点击「客服代表」下拉菜单，选择对应的客服人员。

    - 点击「销售代表」下拉菜单，选择对应的销售人员。

3. 点击 **保存** 完成分配；点击 **取消** 放弃操作。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZGU5MzVkODU0ODVkMzI4NTdiNGZjZGEwMzJlN2Y3NjJfYmRmNWMyNDdmNTViOTA2ZWMxYjAyMDljNGVmNTdhZmRfSUQ6NzY1MTgyNTMwMzIxNTY1NjEzOV8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

---

### 调整信用额度

为客户设置或修改信用额度及过期时间。

**操作步骤**

1. 在客户列表中，点击目标客户右侧操作栏的 **调整信用额度** 链接。

2. 在弹出的「调整信用额度」对话框中，您可以看到「当前额度」。

3. 填写以下信息：

1. 填写完成后，点击 **保存**；点击 **取消** 放弃操作。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=NzRjZDFmOWRkZWM0OTk4MTkyZjJkYWM3MjEzZWVlYjhfNDU0N2MxMjNhNGJlN2EzMTIzNTUzZjdjMGYzY2U3YThfSUQ6NzY1MTgyNTQ0MTIxNjUxNTAyM18xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

**提示**：调整额度后，客户账户中的「信用额度」将即时更新。过期时间到期后，信用额度将失效。

---

#### 分配仓库（单个客户）

为单个客户分配可使用的仓库。

**操作步骤**

1. 在客户列表中，点击目标客户右侧操作栏的 **分配仓库** 链接。

2. 在弹出的对话框中： 

    - 左侧「未分配仓库」列表显示所有可用仓库。

    - 右侧「已分配仓库」列表显示已分配给该客户的仓库。

3. 在左侧列表中勾选要分配的仓库（可使用搜索框快速定位）。

4. 点击中间的 **分配 ＞** 按钮，将选中仓库移至右侧。

5. 如需撤销分配，在右侧列表中勾选仓库，点击 **＜ 取消** 按钮。

6. 确认分配无误后，点击 **保存**；点击 **取消** 放弃所有更改。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=YjkwNmE1NzI0ZGEyZDI2OTg2MzI0NTYwN2EyYTM3MDZfMTAyNDhkZDhjMDA1MThlZDk4MWIyZjc1ODczNTk1NDBfSUQ6NzY1MTgyNTk2NTM1ODAwOTI5N18xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

---

#### 分配物流产品（单个客户）

为单个客户分配可使用的物流渠道产品。

**操作步骤**

1. 在客户列表中，点击目标客户右侧操作栏的 **分配物流产品** 链接。

2. 在弹出的对话框中： 

    左侧「未分配物流产品」列表显示所有可用物流产品。

    右侧「已分配物流产品」列表显示已分配的物流产品。

3. 在左侧列表中勾选要分配的物流产品（可使用搜索框快速定位）。

4. 点击 **分配 ＞** 按钮，将选中产品移至右侧。

5. 如需撤销，在右侧勾选产品后点击 **＜ 取消**。

6. 确认无误后，点击 **保存**。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=ZjAxOTM3ZmVkYzkyNjkyNDJjZDE2Njk0MzQyYjFjZWZfZDhjNjZkMzdjZTdhYmViMDZhYjkxODRhMTIwZGEyODhfSUQ6NzY1MTgyNjExMTY2Nzc1MjExN18xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

### 批量分配仓库

同时为多个客户分配仓库。

**操作步骤**

1. 在客户列表页面，点击 **批量分配仓库** 按钮。

2. 在弹出的「批量分配仓库」对话框中： 

    - 点击「客户」下拉菜单，选择需要批量分配的客户。

    - 在左侧「未分配仓库」列表中勾选仓库（支持搜索）。

    - 点击 **分配 ＞** 将仓库移至右侧「已分配仓库」列表。

    - 如需撤销，勾选右侧仓库后点击 **＜ 取消**。

3. 确认无误后，点击 **保存**；点击 **取消** 放弃操作。

---

### 批量分配物流产品

同时为多个客户分配物流产品。

**操作步骤**

1. 在客户列表页面，点击 **批量分配物流产品** 按钮。

2. 在弹出的「批量分配物流产品」对话框中： 

    - 点击「客户」下拉菜单，选择需要批量分配的客户。

    - 在左侧「未分配物流产品」列表中勾选产品（支持搜索）。

    - 点击 **分配 ＞** 将产品移至右侧「已分配物流产品」列表。

    - 如需撤销，勾选右侧产品后点击 **＜ 取消**。

3. 确认无误后，点击 **保存**。

### 导出客户数据

将当前筛选结果导出为文件。

**操作步骤**

1. 根据需要，先通过筛选条件过滤出要导出的客户范围。

2. 点击 **导出** 按钮。

3. 系统将自动生成并下载导出文件。

> **提示**：导出内容以当前筛选结果为准。如需导出全部客户，请先点击「重置」清空筛选条件，再执行导出。
> 
> 

---

**常见问题**

**创建客户时提示"客户代码已存在"怎么办？**

客户代码在系统中唯一，不能重复。请更换一个新的客户代码后重新提交。

**保存信用额度调整后，列表中数据没有更新？**

请刷新页面后查看最新数据。如问题持续，请联系系统管理员。

**分配仓库/物流产品时，左侧列表为空？**

可能当前系统中尚未配置可用仓库或物流产品，请联系管理员进行配置后再操作。

---

## 公告栏管理

向WMS或者OMS发送公告，宣传面向客户和仓库作业的事项。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=YTRiMzU0MGU0ZTcxY2NhYmIxNjFiYzlkOWY0NWZmYjNfZTdkOTU0ZjRlYzYxZTVlYzJkYTRiM2UyZDgzOGQwOGZfSUQ6NzY1MTgyNjU0MzI0Njc3MzQ1MF8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)

**操作步骤**

1. 点击 基础数据 \- 公告栏管理

2. 点击 “添加”按钮，添加公告信息

    所属系统：确定通告发送的平台

    公告类型：选择通告的类型，有两种，通告和系统更新。

    标题：使用简洁的内容说明通告的内容

    发布时间：确定通告发布时间，定时发布。

3. 点击"确认"按钮完成公告配置

4. 后续有什么需要调整的公告可以点击“编辑”或者“删除”。

![Image](https://internal-api-drive-stream.feishu.cn/space/api/box/stream/download/authcode/?code=YTQ1OTliZGMzZTdhMmVkOWZjMjgyYmM1NzdmNzNhY2VfZjJiMzY5Mjc5M2VhN2JkYjNlZTRlZjIxNmNlZDIyNjFfSUQ6NzY1NDgzNjg1MzI5NjE1NTYxNV8xNzgyNDY0NDU2OjE3ODI1NTA4NTZfVjM)







