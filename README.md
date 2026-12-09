# 独立第三方汽车滤芯适配与测评导购站（Static SEO Site）

本项目是一个面向北美车主的**独立第三方汽车滤芯适配检索与测评导购静态站**（默认品牌名 `AutoFilterGuide`，可通过环境变量自定义），通过客观对比 OEM 规格与主流品牌（Fram、Bosch、Mann、EPAuto、ECOGARD、Motorcraft 等），引导车主前往 Amazon 确认适配并购买，赚取 Amazon Associates 联盟佣金。

基于 Python 3 标准库构建（无第三方依赖），支持对接 Amazon PA-API 5.0 自动获取商品主图、标题与卖点，直接部署至 Cloudflare Pages（零服务器成本）。

---

## 📁 目录结构

```text
luna-auto/
├── site-generator/            # 静态网站生成器核心
│   ├── build.py               # 网站构建脚本与校验器（Python 3 标准库）
│   ├── amazon_api.py          # Amazon PA-API 5.0 客户端（SigV4 + 缓存）
│   ├── pages_static.py        # 指南、品牌对比与信任页面模板
│   ├── data/
│   │   ├── cars.csv           # 车型/OEM/分车型安装步骤主数据
│   │   └── amazon_cache.json  # Amazon API 商品缓存（自动生成）
│   └── templates/
│       └── style.css          # 全局样式源文件（构建时输出至 dist/assets/）
├── db/                        # 车辆车型与滤芯适配数据库（MySQL 导出 SQL，预留后续对接）
│   ├── schema.sql
│   ├── US_MVL.sql
│   ├── US_MVL_Filter.sql
│   └── US_MVL_Region.sql
├── dist/                      # 构建输出目录（直接部署到 Cloudflare Pages）
│   ├── index.html             # 网站首页（支持车型下拉与年份区间检索）
│   ├── assets/style.<hash>.css# 外置指纹化全局样式
│   ├── about-us/index.html    # 关于我们与适配核对方法论
│   ├── contact-us/index.html  # 适配纠错与联系我们
│   ├── reviews/index.html     # 滤芯选购与评估标准
│   ├── faq/index.html         # 常见问题（含 FAQPage JSON-LD）
│   ├── disclosure/index.html  # Amazon 联盟合规披露声明
│   ├── sitemap.xml            # SEO 站点地图
│   ├── robots.txt             # 爬虫规则
│   └── [slug]/index.html      # 车型空调滤芯页 / 发动机进气滤芯页 / 指南与对比页
├── .env                       # 本地密钥与站点配置（已在 .gitignore 中排除）
├── .env.example               # 环境变量模板
├── instructions.md            # 项目运营规范与 SEO 执行手册
├── package.json               # 便捷 npm 运行命令
└── README.md                  # 本文档
```

---

## 🚀 启动与构建方法

### 1. 运行环境要求
* Python 3.8+（无需 `pip install` 任何额外依赖，全部采用 Python 标准库）
* （可选）Node.js / npm（仅用于执行 `npm run` 快捷命令）

### 2. 配置 `.env` 参数（Amazon PA-API 与站点信息）
在项目根目录编辑 `.env`（可参考 `.env.example`）：
```dotenv
AMAZON_ACCESS_KEY=你的PAAPI_AccessKey
AMAZON_SECRET_KEY=你的PAAPI_SecretKey
AMAZON_PARTNER_TAG=你的联盟Tag
SITE_DOMAIN=https://autofilterguide.com
NEXT_PUBLIC_SITE_NAME=AutoFilterGuide
```
> 未配置 PA-API 密钥时，构建器会自动安全回退到本地缓存或 `cars.csv` 已有字段，不会中断构建。

### 3. 网站构建（生成静态页面）
```bash
# 标准构建（优先读取有效缓存，未命中时请求 PA-API）
python3 site-generator/build.py

# 强制刷新 Amazon PA-API 缓存并重新构建
python3 site-generator/build.py --refresh-api
```
或使用 npm 快捷命令：`npm run build`

### 4. 本地预览（启动本地 Web 服务器）
```bash
python3 -m http.server 8000 --directory dist
# 或 npm run preview
```
启动后在浏览器打开：**http://localhost:8000**

---

## 🛍️ 内容与页面结构（多品牌客观对比）

站点围绕车主的真实换滤芯场景组织内容，保持品牌中立：

1. **🚗 车型空调滤芯指南（Cabin Air Filter Guides）**
   * 按具体车型与年份区间整理原厂 OEM 零件号、手套箱/饰板拆装步骤、气流方向箭头说明，并客观推荐普通滤纸、活性炭与 HEPA 升级方案。
2. **⚙️ 发动机空气滤芯指南（Engine Air Filter Guides）**
   * 覆盖原厂等效纸质滤芯与可清洗高流量滤芯的对比，如实说明更换对油耗与发动机保护的实际影响，明确进气盒卡扣与密封胶条安装要点。
3. **🛠️ 通用维护指南（Maintenance Guides）**
   * 如《7 Signs Your Cabin Air Filter Needs Replacing》，解答更换周期、常见症状与 DIY 注意事项。
4. **⚖️ 品牌对比（Brand Comparisons）**
   * 基于公开制造商规格与滤材工艺进行对比（例如 Fram Fresh Breeze vs. Bosch HEPA vs. Mann FreciousPlus），不编造未实测的实验室数据。

---

## 🏢 站点信息与合规页面

* **关于与方法论 (`/about-us/`)**：说明如何通过原厂 OEM 目录与 Amazon Automotive Parts Fit Finder 进行双重适配核对。
* **选购评估标准 (`/reviews/`)**：从密封圈贴合度、滤材类型（纸质/活性炭/HEPA）、气流方向标识与发动机排量差异 4 个维度帮助车主避坑。
* **常见问题 (`/faq/`)**：解答更换周期、气流箭头（Toyota 托盘 `UP` 与滤芯 `AIR FLOW` 区别）、Magnuson-Moss 原厂质保法等核心疑问。
* **联盟披露声明 (`/disclosure/`)**：明确披露 Amazon Associates 联盟关系及动态价格规则。
* **适配纠错联系 (`/contact-us/`)**：供车主提交 OEM 零件号更新或车型适配差异反馈。

---

## 📝 页面内容维护与扩展

1. **添加新车型 / 页面**：
   * 打开 `site-generator/data/cars.csv`，新增一行（填写 `slug`、车型年份、OEM 零件号、推荐商品 ASIN、位置、注意事项、`faq_json` 与 `install_steps`）。
   * 若配置了 Amazon PA-API 密钥，商品主图、标题与卖点可自动由 `pick_*_asin` 拉取。
2. **重新构建**：
   * 运行 `python3 site-generator/build.py`（构建器会自动校验列错位、ASIN 格式、重复 `slug` 与内链有效性）。
3. **样式修改**：
   * 修改 `site-generator/templates/style.css`，重新构建会自动生成带哈希指纹的 CSS 文件。

---

## 🌐 部署至 Cloudflare Pages

1. 登录 Cloudflare 控制台，进入 **Workers & Pages**。
2. 创建新项目，选择 **Pages -> Upload Assets**（直接上传）。
3. 将构建好的 **`dist/`** 文件夹整体上传。
4. 绑定自定义域名（如 `autofilterguide.com`），Cloudflare 会自动配置免费 SSL/HTTPS 证书。
5. 将 `https://your-domain.com/sitemap.xml` 提交至 Google Search Console。
