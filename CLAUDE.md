# 项目：独立第三方汽车滤芯适配与测评导购站

## 架构与技术栈
* **架构**：纯静态 HTML 网站生成器（Pure Static Site Generator），零服务器成本托管于 Cloudflare Pages
* **品牌定位**：**独立第三方汽车滤芯适配与测评导购站**（默认站点名 `AutoFilterGuide`，可通过 `NEXT_PUBLIC_SITE_NAME` 自定义），客观对比多品牌滤芯（EPAuto、Bosch、Fram、ECOGARD、Motorcraft、Mann 等）
* **技术**：Python 3 标准库（无需第三方库）+ 外置指纹化 CSS（`/assets/style.<hash>.css`，自适应、支持深色模式）+ Schema.org JSON-LD 结构化数据
* **核心代码**：
  * `site-generator/build.py`：构建脚本与构建期校验
  * `site-generator/amazon_api.py`：Amazon PA-API 5.0 客户端（SigV4 签名 + 本地缓存 + CSV 回退）
  * `site-generator/pages_static.py`：维护指南、品牌对比与信任页面模板
  * `site-generator/data/cars.csv`：车型、OEM 零件号与分车型安装步骤主数据
  * `site-generator/templates/style.css`：全局样式源文件
  * `dist/`：构建输出目录

## 运行命令
* **构建网站**：`python3 site-generator/build.py`（加 `--refresh-api` 可强制刷新 Amazon API 缓存）
* **本地预览**：`python3 -m http.server 8000 --directory dist` 或 `npm run preview`

## 合规与联盟规则
* 所有 Amazon 链接带 `tag` 与 `rel="sponsored nofollow noopener"`
* 不硬编码商品价格，按钮文案统一使用 `"Check Current Price on Amazon →"` 或 `"Check Price: ..."`
* 页面顶部与页脚必须包含联盟披露声明：`"As an Amazon Associate I earn from qualifying purchases."`
* 不编造未实测的实验室数据；每车型的安装步骤与照片需基于真实车型结构填写
* 提醒用户以 Amazon 页面 Automotive Parts Fit Finder 结果为最终适配准则
