# 城市弧度宣传片 · City Arc

给支持 Agent Skills 的创作助手一个城市名，生成一支讲述当地风光与生活的 39 秒纯宣传片。

```text
$city-arc 苏州
```

也可以选中「城市弧度宣传片」后直接输入城市名。首次测试可以先说「泉州，只做分镜」，确认内容后再制作。默认只交付一支横屏 MP4，不带聊天录屏或操作演示。

## 使用方式

1. 保留完整的 `city-arc/` 目录，按所用客户端的方式导入该目录或放入技能搜索路径。只导入 SKILL.md 会缺少生成脚本。
2. 使用支持联网检索、图片生成、本地文件和命令执行的助手。准备 Python 3.10 以上、FFmpeg 和 ffprobe、中文字体。建议使用 Noto Serif CJK SC 或思源宋体。
3. 在相应 Python 环境中运行以下命令，确认依赖与字体可用。

```bash
python3 -m pip install "numpy>=1.24" "Pillow>=10"
python3 -B city-arc/scripts/city.py doctor
```

4. 调用技能并输入城市名。原生支持 @ 提及的客户端也可输入 `@city-arc 泉州`。具体唤起方式由所用客户端决定。

## 从城市名到影片

助手检索本地资料，选择有辨识度的景物和文化主题，写出 28 个镜头的城市脚本。把屋脊、桥面、器物边沿等安排在统一的视觉高度，以有节奏的匹配剪辑串起故事。默认按一张片头、九组三联画和一张金色书法片名制作素材，再由脚本处理镜头运动、光雾粒子、双语字幕、音乐和输出校验。

图像生成与检索由调用该技能的助手负责，可能消耗对应平台额度。脚本在本地合成，随包提供的配乐由程序生成。若宿主没有出图能力，也可使用自己拍摄或获准使用的 28 张横向图片。片中历史场景属于艺术化重现，发布前请核对事实和素材使用范围。

## 项目文件

| 路径 | 作用 |
| --- | --- |
| [city-arc/SKILL.md](city-arc/SKILL.md) | 调用规则和自动制片流程 |
| [city-arc/references/direction.md](city-arc/references/direction.md) | 镜头语言、时间分配、字幕与弧线调校 |
| [city-arc/scripts/city.py](city-arc/scripts/city.py) | 初始化、分镜检查与出图提示词 |
| [city-arc/scripts/render.py](city-arc/scripts/render.py) | 场景合成、预览、视频编码和校验 |
| [city-arc/scripts/score.py](city-arc/scripts/score.py) | 生成与画面同步的双声道音乐 |
| [city-arc/agents/openai.yaml](city-arc/agents/openai.yaml) | 名称与调用示例 |

输出为 1920 × 1080、30 fps、1170 帧的 H.264 / AAC MP4。源码不包含示例城市的私有素材、账号信息或第三方音频文件。
