# Amazon 联盟项目：汽车滤芯内容站执行手册

## 1. 项目概述
- **模式**：SEO 内容站，通过 Amazon Associates 联盟链接赚取佣金
- **赛道**：汽车保养件，先做滤芯，再扩展到雨刷、刹车片、火花塞
- **市场**：美国（可调整）
- **形态**：纯静态 HTML 网站，免费托管，只付域名费（约 10 美元/年）

## 2. 为什么选汽车滤芯
- 搜索意图明确，例如“2018 Honda CR-V cabin air filter”
- 车型 + 年份的长尾词竞争相对低，可模板化布局
- 用户买之前必须查适配，转化意图强
- 有复购，约每 1–2 万英里更换一次
- 劣势：单价低、佣金率低，要靠页面数量取胜，且适配信息必须准确

## 3. 内容策略
先做 **cabin air filter（空调滤芯）**，用户最容易自己更换，搜索需求最清晰。

### 第一批 20 页分配
| 数量 | 类型 |
|---|---|
| 10 页 | 热门车型 cabin air filter |
| 5 页 | 同车型 engine air filter |
| 3 页 | 通用指南 |
| 2 页 | 品牌对比 |

### 选题规则
- 车型：Toyota Camry/RAV4/Corolla、Honda Civic/CR-V/Accord、Ford F-150、Chevrolet Silverado、Nissan Rogue、Tesla Model 3 等
- 年份：2013–2022 年款
- 关键词格式：`[年份] [品牌] [车型] cabin air filter`
- 同车型多个年份可合并成一页，如 2016–2020
- 用 Google 自动补全、Google Keyword Planner、Ahrefs 或 Semrush 验证搜索量

## 4. 四种页面设计

### 4.1 车型页
- **示例标题**：Best Cabin Air Filter for 2017–2022 Honda CR-V (Fit Guide + Top 3 Picks)
- **网址**：`/honda-cr-v-cabin-air-filter/`
- **结构**：
  1. 披露声明 + 一句结论 + 2 个按钮
  2. 适配表：年款、发动机、OEM 零件号
  3. 3 款推荐（适合谁、优点、缺点、按钮）
  4. 更换周期与位置
  5. 6 步安装教程（配自己拍的照片）
  6. FAQ
  7. 内链：同车型 engine air filter、通用指南

### 4.2 Engine air filter 页
- **示例标题**：2016–2020 Toyota Camry Engine Air Filter: Which One to Buy and When to Replace
- **与车型页的区别**：
  - 增加“怎么判断该换”，用脏污对比图
  - 如实说明换滤芯对油耗和动力影响很小，主要是保护发动机
  - 区分原厂款、普通款、高流量款，并写清高流量款的利弊
  - 安装步骤写清卡扣位置、方向和常见错误

### 4.3 通用指南页
- **示例标题**：How to Tell If Your Cabin Air Filter Needs Replacing (7 Signs + Photos)
- **作用**：吃泛搜索流量，并给车型页输送内链权重
- **结构**：30 秒结论 → 7 个症状 → 对比照片 → 不换的后果 → DIY 与修理店对比 → “按车型查找”入口
- 联盟链接较少，只放 2–3 个通用款

### 4.4 对比页
- **示例标题**：Fram vs Bosch vs Mann Cabin Air Filter: Which Is Worth It?
- **结构**：结论先行 → 对比表（价格、滤材、活性炭、适配范围、质保）→ 各品牌小节 → “我们怎么评测”说明 → 车型页内链
- 没有实测就不要写实测数据

### 通用页面规则
- 披露声明放在页面顶部，页脚也要有
- 每页标明“最后更新日期”，定期复查适配和链接
- 价格不写死，用“Check current price”按钮
- 链接加 `rel="sponsored nofollow noopener"`
- 每页必须有原创内容：自己的判断、自己拍的照片

## 5. 适配信息核对（最重要）
- 使用 Amazon 页面上的 **Automotive Parts Fit Finder** 核对
- 再用品牌官网适配表或车主手册做第二次核对
- 记录 OEM 零件号
- 适配出错会造成退货和差评，宁可少写也不要写错

## 6. 技术方案

### 6.1 为什么不用 PA-API 批量挂商品
- 需要先有 3 笔合格销售才能申请，调用额度与销量挂钩
- 纯 API 商品页内容单薄，Google 排名差
- 价格和库存有展示时限要求，违规可能被封号
- Amazon 近年在推 Creators API 替代 PA-API，用之前核对官方文档的当前条件
- 前期：手写内容 + SiteStripe 手动生成链接
- 后期：有销量后再接 API，用于自动更新价格、库存、图片，或做“车型 → 适配滤芯”的查询工具

### 6.2 托管：不需要租服务器
- **推荐**：Cloudflare Pages（免费套餐，静态请求和带宽不限量，无需绑卡）
- **域名**：约 10 美元/年，是唯一必须付的钱，以注册页价格为准
- **不建议**：Vercel Hobby 和 GitHub Pages 的免费条款对商业用途有限制，联盟站建议避开
- **备选**：Netlify（免费计划允许商业使用，但有额度限制）
- 传统虚拟主机只有在以后要用 WordPress 时才需要

### 6.3 批量生成器
文件：`site-generator/cars.csv` 和 `site-generator/build.py`

1. 把两个文件放在同一个文件夹，安装 Python 3
2. 打开 `cars.csv`，**一行就是一个页面**
3. 字段：`slug, years, make, model, part, oem, pick_a, link_a, pick_b, link_b, location, interval, my_notes, photo1, photo2`
4. 修改 `build.py` 中的 `DOMAIN`
5. 运行 `python build.py`
6. 生成 `dist/`，包含所有页面、首页和 `sitemap.xml`

**注意**：
- `my_notes` 和照片必须真实填写，否则几十页只有车型名不同，会被判为重复内容
- `link_a` 和 `link_b` 要换成你的联盟链接
- 模板是精简版，可在 `PAGE` 模板中追加对比表、FAQ、安装步骤

## 7. 部署步骤
1. 注册 Cloudflare，购买域名
2. 进入 Workers & Pages，创建 Pages 项目，选择直接上传
3. 上传 `dist/` 文件夹
4. 绑定域名，HTTPS 自动配置
5. 以后改了表格：重新运行脚本，再上传 `dist/`（或用 GitHub 仓库自动构建）
6. 把 `sitemap.xml` 提交到 Google Search Console

## 8. 合规清单
- [ ] 每页顶部有披露声明：“As an Amazon Associate I earn from qualifying purchases.”
- [ ] **180 天内产生 3 笔合格销售**，否则账号会被关闭
- [ ] 价格不写死，不展示过时价格
- [ ] 不在邮件里直接放带联盟标记的链接
- [ ] 联盟链接不放在离线材料、PDF、电子书里
- [ ] 开工前在联盟后台核对各品类当前佣金率

## 9. 风险与对冲
- Amazon 佣金率和政策会变，不要把收入全押在 Amazon
- 发展自己的邮件列表，并加入其他联盟项目（品牌联盟、Impact、ShareASale 等）
- Google 算法更新会造成流量波动，内容要真实有价值，避免纯 AI 批量产出
- 现实预期：SEO 站通常 6–12 个月才有明显收入

## 10. 执行计划

### 第 1 个月：搭建
- 注册联盟账号、域名、Cloudflare
- 做 3–5 个车型页，充分写好原创内容和照片
- 部署上线，提交 sitemap

### 第 2–3 个月：扩充
- 做满 20 页（10 车型 + 5 engine + 3 指南 + 2 对比）
- 完成首批内链
- 用 Search Console 观察收录与关键词

### 第 4–6 个月：优化
- 看哪些页面有点击和转化，优先优化
- 扩展到雨刷、刹车片等保养件
- 开始积累邮件列表

### 6 个月以后
- 页面超过 50–100 页后，考虑改用 Astro 或 Hugo
- 有销量后接入 API，做车型查询工具
- 评估是否开宠物细分品类的第二站

## 11. 每页上线前检查清单
- [ ] 适配信息已用两个来源核对
- [ ] OEM 零件号已填写
- [ ] 有自己的判断和笔记，不是只换车型名
- [ ] 有自己拍的照片
- [ ] 披露声明在顶部
- [ ] 联盟链接已替换，带 `rel="sponsored nofollow noopener"`
- [ ] 没有写死价格
- [ ] 标明了最后更新日期
- [ ] 有内链指向相关页面
- [ ] 标题和描述包含主关键词
