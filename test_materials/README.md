# 测试素材

本目录是《软件测试文档》第 3.3 节与附录 A 所述样本的随仓库副本，供团队成员各自跑测试与现场演示时直接取用，不必现场造数据。

## 文件清单

| 文件 | 用途 |
|---|---|
| `本地OCR演示样本.pdf` | 2 页正常 PDF：上传、在线阅读、翻页、OCR 任务、导出 |
| `扫描件OCR演示.png` | 界面截图：分享链接只读访问（禁止下载）的期望形态 |
| `真实扫描件OCR.pdf` | 2 页矢量“设备登记记录”，用于贴近真实排版的 OCR 识别演示 |
| `真实扫描件OCR.png` | 上者的页面图像，作为识别结果的人工对照 |
| `损坏文件.pdf` | 29 字节截断文件：内容校验失败（invalid_or_encrypted_pdf） |
| `超出大小限制.bin` | 21 MB 定长数据：验证 20 MiB 上传上限拒绝 |
| `render/page-1.png`、`page-2.png` | 上述 2 页 PDF 的 1275×1650 渲染基准图，用于比对按页渲染结果 |

## Windows 现场使用

先按 `docs/team/getting-started.md` 安装项目后端及前端依赖。主站解释器需要可导入 cv2；生成加密样本的解释器需要安装主系统依赖及 pypdf；浏览器检查使用项目 Playwright 对应的 Chromium。在仓库根目录执行：

```powershell
python scripts/run_demo_checks.py --manual
```

脚本使用新的临时 SQLite 库和存储目录，准备三个角色账号、14 条分页记录和检索索引，启动正常网页/接口（5173/8000）及降级网页/接口（5174/8001）。终端打印实际目录。演示期间保持终端开启，全部结束后回车。文件选择框使用仓库内的 `test_materials/demo`。

在独立的另一套临时环境上运行 36 条接口检查与 4 项浏览器检查：

```powershell
python scripts/run_demo_checks.py
```

默认用 `pdf_system/.venv/Scripts/python.exe` 启动后端，用执行启动器的 Python 准备样本。解释器位置不同可传 `--backend-python` 和 `--prepare-python`。自动模式使用 18640、18641、18650、18651 端口；结果保存在打印目录的 results.json。两种模式均不启动 OCR worker，以便观察排队、取消与重试。演示用账号和索引由脚本写入临时数据库。

## 注意事项

- `超出大小限制.bin` 是 21 MB 垃圾数据，只为触发上限，不含任何有效内容；需要重建时用
  `fsutil file createnew 超出大小限制.bin 22020096`（Windows）或
  `truncate -s 22020096 超出大小限制.bin`（Linux / macOS）。
- `真实扫描件OCR.pdf` 与 `.png` 为合成的设备登记表，不含真实人员信息，可对外分发。
- 素材一旦替换，请同步核对《软件测试文档》附录 A 的样本编号，避免文档与文件对不上。
