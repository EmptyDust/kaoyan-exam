# 开发与发布

服务端使用 Python 标准库，前端是原生 JavaScript、HTML 和 CSS。功能应能在没有本机题库和历史答卷的情况下启动。通用测试使用临时目录和合成数据。

```sh
python3 -m unittest discover -s tests -v
node --check public/app.js
python3 tools/check_publish.py          # 检查已经暂存的 Git 内容
python3 tools/check_publish.py --tree HEAD
```

只提交程序、通用测试、文档和已审阅的渲染依赖。题库、试卷、题面转录、答案册、商业讲义、答题图片、会话、计时状态、来源清单和本机导入脚本均留在本机。新增文件必须先审阅，再登记到 `publication-manifest.json` 的 `files` 中并显式暂存。检查器直接读取 Git 暂存区或提交中的文件，不以工作区代替待发布内容。

不要删除或覆盖用户现有的 `bank/`、`sessions/`、`resources/`、`papers/`、`sources.json`、`study-state.json` 等本机数据。升级前自行备份；发布检查不能替代对题面、版权和个人信息的人工审阅。第三方组件沿用各自许可证。
