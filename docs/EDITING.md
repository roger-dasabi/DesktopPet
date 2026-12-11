# 内容编辑

## 素材

素材位于 `assets/characters/<素材目录>/<皮肤ID>/<动作>/00.png` 等路径。从 00 开始使用两位编号。现有图片为 192×160 的透明 PNG。将人物脚底对齐到 y=155、水平中心对齐到 x=96。每套动作保持画布和锚点一致。默认人物高度为 140 个 Qt 逻辑像素，可在系统设置调整。

`data/animations.json` 包含 fps、frames、loops、facing 和 next。loops 为 0 时循环播放，正数表示有限次循环，facing 为 1 表示原图向右，-1 表示向左。程序会自动镜像。缺失时依次尝试人物默认皮肤、默认待机及软件绘制图形。

`tools/make_art.py` 可重新生成出厂素材，会覆盖同名 PNG。运行前请把自制素材移到安全位置。替换后需重新打包才能把图片带入 EXE。

## 新角色

1. 在 `data/characters.json` 新增唯一 ID，设置 name、tags、cost 和 color，可加 drive 控制专属行为倾向。cost=0 表示初始解锁。
2. 按角色配置中的 asset_dir 放入素材，未指定 asset_dir 时使用角色 ID。缺图时会显示程序绘制的临时图形。可复制已有动作目录作为文件命名参考。
3. 在 `data/dialogues.json` 增加同名台词数组和可选的 context（night、sad、close）。
4. 在 `data/settings.json` 的 romance 中列出允许发展亲密关系的组合。一般关系仍有独立双向数值。relationship 按从小到大排序，起点为 0。
5. 重新启动并使用独立存档目录验证。既有存档会初始化新增角色，角色 ID 请长期保持稳定。

## 互动、台词和剧情

`data/interactions.json` 的每个条目包含显示名、发起方、门槛、双向好感变化数组、心情、体力、冷却秒数、动画、道具和自动触发权重。pair 是马超元歌专属条件。新增互动时在 `data/dialogues.json` 的 pairs 下补写相同 ID 的两句台词。马超和元歌的专属文本依人物顺序播出。道具 ID 和动画 ID 必须已定义。

`data/events.json` 按顺序列出专属剧情。id 必须唯一且稳定，after 为前置剧情 ID 或 null，min 为双方达到的关系阶段，count 是各自互动次数，night 限制夜间，special 要求马超醋意。条件满足后由定时器随机抽取。当前事件系统绑定马超和元歌，新增其他角色组合的专属事件需要扩展筛选逻辑。

