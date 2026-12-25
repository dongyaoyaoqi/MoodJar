# MoodJar 桌面心情罐 🫙✨

> 把每天的心情，装进一只桌面玻璃罐里。日积月累，罐子被你的情绪颜色一点一点填满，
> 成为一件只属于你的「桌面情绪艺术品」。

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Deps](https://img.shields.io/badge/依赖-零第三方-brightgreen)
![Size](https://img.shields.io/badge/体积-约_20_KB-lightgrey)

---

## 为什么做它

移动端情绪记录 App 已经很多，但几乎都是「表单 + 报表」的冷冰冰形态。MoodJar 想做的是：
**情绪可视化不该是报表，而是一件可以摆在桌面上、看得见摸得着的「实物」**。

它不弹通知、不打断你、不统计你的数据上传云端。它就安静地待在桌面角落，等你想起来的时候，
点一下、放一颗珠子。一个月后回头看你填满的那只罐子——那就是你这一段日子的颜色。

## 特性

- 🎨 **零第三方依赖** —— 只用 Python 标准库（tkinter），装个 Python 就能跑
- 🪟 **桌面原生** —— 无边框、透明背景、置顶、可拖拽，像一件真实摆件
- 🫙 **实物隐喻** —— 心情变成彩色珠子，落入罐中层层堆叠
- 🔒 **隐私安全** —— 数据只存在本机 JSON，绝不上传
- 📊 **情绪统计** —— 双击查看分布、常驻情绪；支持导出 JSON
- 🎁 **满罐封存** —— 罐子满了自动封存、开启新罐，像收集一段段时光

## 快速开始

要求：**Python 3.8+**（无需任何第三方库）

```bash
# Windows：双击 run.bat，或
python main.py

# macOS / Linux
python3 main.py
```

### 交互方式

| 操作 | 效果 |
| --- | --- |
| 左键拖动 | 移动罐子到任意位置 |
| 右键 | 打开心情调色盘，点一个颜色放下此刻的心情 |
| 双击 | 查看情绪统计 |
| 右键 → 调色盘外任意处 | 关闭调色盘 |

心情与颜色对应：

| 心情 | 颜色 | | 心情 | 颜色 |
| --- | --- | --- | --- | --- |
| 开心 | 🟡 | | 治愈 | 🟢 |
| 平静 | 🔵 | | 疲惫 | 🟣 |
| 元气 | 🟠 | | 难过 | 🔷 |
| 期待 | 🩷 | | 生气 | 🔴 |

### 命令行

```bash
python main.py --reset   # 清空本地数据，重新开始
```

## 数据存储

- 历史记录：`~/.moodjar/history.json`（Windows 即 `C:\Users\<你>\.moodjar\`）
- 满罐封存：`~/.moodjar/archive_<日期>.json`

## 项目结构

```
MoodJar/
├── main.py          # 全部程序（单文件，约 20 KB）
├── run.bat          # Windows 一键启动
├── run.sh           # macOS / Linux 一键启动
├── requirements.txt # 无第三方依赖说明
├── .gitignore
└── LICENSE          # MIT
```

## 已知说明

- 透明背景依赖 Windows 的 `-transparentcolor`；在 macOS / Linux 下会自动降级为深色不透明背景。
- 首次使用建议把它拖到你喜欢的位置，它会一直待在那里。

## License

[MIT](./LICENSE) © 2026
