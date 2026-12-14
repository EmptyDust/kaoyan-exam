# 开发与发布

服务端使用 Python 标准库，前端是原生 JavaScript、HTML 和 CSS。功能应能在没有个人题库和历史答卷的情况下启动。通用测试使用临时目录和合成数据，真题库验证检查已登记题库及其图片依赖。

```sh
python3 -m unittest discover -s tests -v
node --check public/app.js
python3 tools/check_publish.py          # 检查已经暂存的 Git 内容
python3 tools/check_publish.py --tree HEAD
```

只提交程序、测试、文档、渲染依赖、历年试卷来源目录页面与链接目录，以及 `publication-manifest.json` 明确列出的历年真题 JSON 和题面 PNG。真题内容保留来源，范围见 `BANK-SOURCES.md`。个人专题与错题汇总、原卷 PDF、答案册 PDF、商业讲义、答题图片、会话、计时状态、本机来源清单和导入脚本继续留在本机。新增文件必须先审阅，再登记到 `publication-manifest.json` 的 `files` 中并显式暂存。检查器直接读取 Git 暂存区或提交中的文件，不以工作区代替待发布内容；不要删除全局隐私检查或放行整个资料目录。

不要删除或覆盖用户现有的 `bank/`、`sessions/`、`resources/`、`papers/`、`sources.json`、`study-state.json` 等本机数据。升级前自行备份；发布检查不能替代对题面、版权和个人信息的人工审阅。第三方组件沿用各自许可证。

标注排版的浏览器回归可在安装 Playwright 及其 Chromium 后运行 `node tests/annotations.browser.mjs`。测试使用独立的无头浏览器、临时题库和答卷，检查深浅主题及桌面、窄屏下的跨行跨段、公式、代码、表格、选项和重叠标注，比较标注前后的文字位置，并验证清除、切题与刷新恢复。
