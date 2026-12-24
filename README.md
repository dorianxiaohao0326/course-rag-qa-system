# 知页 CourseQA · 软件工程课程助手

Phase 2 本地 MVP。单用户使用 Vue 3 导入课程资料，在 Flask 上执行字符级 TF-IDF 检索、原文摘录和引用定位。SQLite 保存资料片段。无需 API Key 或独立数据库服务。

## 启动

使用 Python 3.12、Node.js 22.18 和 npm。在仓库根目录执行。已有 webdev_3.12 环境时直接激活，没有时先运行 `conda create -n webdev_3.12 python=3.12`。

```sh
conda activate webdev_3.12
python -m pip install -r backend/requirements.txt
python run.py
```

首次启动需要联网安装前端依赖。后续只需在已激活的环境中运行 `python run.py`。启动器在依赖目录缺失时执行 npm ci，构建 Vue 后由 Flask 提供页面和 API。访问 [本机应用](http://127.0.0.1:5000/) 或 [健康检查](http://127.0.0.1:5000/api/health)，用 Ctrl+C 停止。端口 5000 需空闲。Windows 已联调，Linux 运行结果待验证。

前端开发时保持 Flask 运行，在 frontend 目录执行 `npm run dev`，访问 Vite 输出的地址。修改后端代码需要重启 Flask。

## 五分钟演示

1. 选择“载入示例课件”，导入两份脱敏材料。也可在知识库上传 PDF、PPTX、DOCX、MD 或 TXT，每份不超过 20 MB。
2. 提问“什么是回归测试？”，点击 [1] 查看 Markdown 标题、原始行号和正文。
3. 打开检索调试，输入“黑盒测试”，比较 Top-K 为 1 和 3 时的片段和分数。
4. 回到问答，提问“瀑布模型和敏捷开发有什么区别？”。设置 Top-K 为 1 后再次提问，检查证据不足提示。
5. 在仅有示例资料时提问“什么是单元测试？”，检查拒答。在知识库删除示例后重新查询，检查索引刷新。

## 配置 OpenAI 或兼容中转站

1. 在「模型设置」点击「宁波大学」填入 https://token.nbu.edu.cn/v1（支持校园内网解析），或选择 OpenAI 官方地址、输入其他服务商的公网 HTTPS Base URL。不要追加 /models 或 /chat/completions。
2. 输入对应服务的密钥。点击「获取模型列表」选择聊天模型，或直接填写模型 ID。列表中可能包含非聊天模型。
3. 点击「测试连接」会向当前所选服务发送一次简短的聊天请求，可能计费，不含课程资料。测试成功不会自动保存。
4. 勾选在线问答并保存。提问时仅在证据充分时向该服务发送问题和相关片段。在线请求失败或引用无效时显示本地摘录。取消勾选并保存可关闭在线问答。

可选用 backend/.env.example 作为 backend/.env 模板。LLM_BASE_URL、LLM_API_KEY、LLM_MODEL 仅提供默认值，启动时仍为本地模式。使用可信服务并为不同地址配置各自的密钥。更换地址后重新输入密钥。

运行离线适配器检查可执行 `python -m pip install pytest` 和 `python -m pytest backend/tests/test_provider.py -q`。测试通过模拟响应完成，不代表实际服务已连通。

## 限制与隐私

- 会话设置保存在服务端内存，一小时无操作或服务重启后失效。仅支持 Bearer 认证、非流式 Chat Completions 文本模型。纯本地问答无需密钥。
- 支持 PDF 文本层、幻灯片文本框、Word 正文段落及 UTF-8 或 GB18030 文本。扫描件请先执行 OCR，旧版 Office 文件请先另存为新版。图片、表格和嵌入对象可能遗漏。
- 检索依赖文字重合，部分同义改写可能漏召回。分数不代表答案正确率。请对照引用核验。
- 原始上传文件不长期保存。提取的正文、文件名和位置以明文保存在本机 data/index/course.sqlite3。仅运行在可信本地环境。不要提交真实课程资料、数据库或密钥。仅将脱敏样本放入 data/samples/。

## 工程文档

[需求与用户故事](docs/01-requirements.md) · [架构与 API 契约](docs/02-architecture.md)
