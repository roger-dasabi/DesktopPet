# 超元桌宠日记

一款在 Windows 桌面上本地运行的简体中文养成游戏。初始伙伴是银发枪手马超和白发傀儡师元歌。服装、立绘、台词和剧情采用原创设计。

## 启动

- Windows 10 / 11 x64。开发环境使用 Python 3.12。
- 源码启动时，在项目目录双击 `run.bat`。首次需要网络下载虚拟环境依赖。也可以运行 `.venv\Scripts\python.exe main.py`。
- 有 EXE 时可直接打开 `dist\ChaoYuanDesktopPet.exe`。游戏运行期间无需网络。
- 拖起桌宠后松手可让它自然落下。双击查看属性，右键可打开快捷菜单。
- 在管理面板选择当前人物和互动对象。互动前两人会先会合。互动需要人物可见，部分互动还需要背包道具或达到双向关系门槛。
- 通过任务页签到、完成任务和陪伴获取金币，在商店购买道具和装扮。图鉴仅显示马超和元歌。
- 所有桌宠隐藏后仍可从系统托盘打开管理面板，或退出。窗口顶边落脚默认关闭，可从系统设置开启。

## 保存与打包

游戏每分钟保存一次，正常退出时也会保存。存档位于 `%LOCALAPPDATA%\ChaoYuanDesktopPet`。主文件是 `diary.sqlite3`，上一次保存为 `diary.backup.sqlite3`。损坏文件会保留为带时间戳的副本，系统会尝试读取备份。手动还原前先退出游戏，将两个文件另存，再把有效备份复制为主文件。

运行 `build.bat`，PyInstaller 会使用 `ChaoYuan.spec` 打包。自动化测试使用 `.venv\Scripts\python.exe -m pytest -q`。

- [开发计划](DEVELOPMENT_PLAN.md)
- [素材、角色、对话及剧情编辑](docs/EDITING.md)
- [功能及验收记录](docs/VERIFICATION.md)

