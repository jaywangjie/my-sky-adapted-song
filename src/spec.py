# -*- coding: utf-8 -*-
"""
《我的天空》硬装训练营改编版 —— 歌词与时间轴规格
=================================================
- 段落结构 / 每句字数 / 节拍位置 对齐原曲（《我的天空》NZBZ，约90BPM），
  歌词内容全部改写为硬装训练营 11 天的学习内容。
- 伴奏为原创风格化编曲（非原曲旋律），人声为 TTS 演绎。
- offset = 每句相对该段落起点的秒数（按原曲 LRC 时间轴折算）。
- voice: rap / rap2 / chorus / chorus2 / eng / tag
"""

BPM = 90.0
BAR = 60.0 / BPM * 4  # 2.6667s
SR = 44100

# 和弦（MIDI 三和弦），按小节循环
CHORDS_VERSE = ["Am", "F", "C", "G"]       # 前奏 / Hook / 主歌
CHORDS_PRE = ["F", "G", "Am", "C"]         # 预副歌
CHORDS_HOOK = ["C", "G", "Am", "F"]        # 副歌钩子句 "在我的天空"
CHORDS_BRIDGE = ["C", "G", "Am", "F"]      # 桥段

# 每行: (offset, text, voice)
SECTIONS = [
    {
        "name": "intro",
        "start": 0.0,
        "dur": 21.7,
        "chords": CHORDS_VERSE,
        "drums": "build",
        "lines": [],
    },
    {
        "name": "hookA",
        "start": 21.3,
        "dur": 21.6,
        "chords": CHORDS_VERSE,
        "drums": "verse",
        "lines": [
            (0.00, "再见了昨天", "rap2"),
            (1.13, "I wanna say goodbye", "eng"),
            (2.72, "告别昨天的我", "rap2"),
            (3.88, "I want a new life", "eng"),
            (5.26, "背起行囊走进机房和未来", "rap2"),
            (8.06, "穿上工装变成工程师模样", "rap2"),
            (10.88, "拿起我的扳手 不再徘徊", "rap2"),
            (13.59, "系好防静电带 不再紧张", "rap2"),
            (16.29, "Now I wanna say hello hello", "eng"),
            (18.72, "我的战场 hello hello", "rap2"),
        ],
    },
    {
        "name": "pre1",
        "start": 42.9,
        "dur": 29.2,
        "chords": CHORDS_PRE,
        "drums": "pop",
        "lines": [
            (0.00, "在无尘的机房", "chorus"),
            (3.32, "所有都快要就位", "chorus"),
            (5.88, "至少我有图纸", "chorus"),
            (8.44, "也为上电感动", "chorus"),
            (11.38, "原来点亮的起点", "chorus"),
            (14.32, "就在我手心里面", "chorus"),
            (16.94, "只要我敢去闯", "chorus"),
            (19.38, "线缆排成彩虹", "chorus"),
            (22.57, "在我的天空", "hook"),
        ],
    },
    {
        "name": "verse",
        "start": 72.2,
        "dur": 43.9,
        "chords": CHORDS_VERSE,
        "drums": "verse",
        "lines": [
            (0.00, "军训的口号喊醒清晨六点的操场", "rap"),
            (2.63, "汗水流进了迷彩服淬炼我的模样", "rap"),
            (5.37, "服务器存储和交换机写进我脑海", "rap"),
            (8.13, "Atlas的算力点亮AI的向往", "rap"),
            (11.32, "集成化的勘测图纸画满了理想", "rap"),
            (13.69, "示范站的参观让我看见了远方", "rap"),
            (16.31, "华为云组网把万物连成了海洋", "rap"),
            (19.12, "项目经营的账本我慢慢在成长", "rap"),
            (22.19, "设备上架螺丝每一颗都要拧响", "rap"),
            (24.69, "线缆布放横平竖直像列队一样", "rap"),
            (27.50, "质检验收的标准刻在我的心上", "rap"),
            (30.25, "上电的瞬间风扇歌唱灯光闪亮", "rap"),
            (33.13, "ECC800守着机房夜晚的安康", "rap"),
            (35.70, "微模块的冷通道藏着凉凉的风", "rap"),
            (38.54, "FusionCompute把资源练成钢", "rap"),
            (41.13, "OceanStor装得下我所有的梦想", "rap"),
        ],
    },
    {
        "name": "pre2",
        "start": 116.1,
        "dur": 33.5,
        "chords": CHORDS_PRE,
        "drums": "pop",
        "lines": [
            (0.00, "在无尘的机房", "chorus"),
            (1.88, "所有的灯都点亮", "chorus"),
            (4.38, "至少我有战友", "chorus"),
            (6.94, "也为结班感动", "chorus"),
            (9.81, "原来成长的起点", "chorus"),
            (12.75, "就藏在我心里面", "chorus"),
            (15.44, "只要我敢去闯", "chorus"),
            (17.88, "云端就有彩虹", "chorus"),
            (21.00, "在我的天空", "hook"),
        ],
    },
    {
        "name": "bridge",
        "start": 149.5,
        "dur": 21.3,
        "chords": CHORDS_BRIDGE,
        "drums": "soft",
        "lines": [
            (0.00, "hello hello 机房在为我点亮", "chorus2"),
            (2.59, "hello hello 风扇在为我歌唱", "chorus2"),
            (5.32, "hello hello 柴火灶还飘着香", "chorus2"),
            (8.12, "hello hello This is my new life", "eng"),
            (12.15, "考卷在为我等待", "chorus2"),
            (14.78, "在那结班的舞台", "chorus2"),
            (17.41, "找到属于我的岗", "chorus2"),
        ],
    },
    {
        "name": "final",
        "start": 170.8,
        "dur": 53.0,
        "chords": CHORDS_PRE,
        "drums": "pop",
        "lines": [
            (0.00, "在无尘的机房", "chorus"),
            (2.37, "所有都快要就位", "chorus"),
            (4.87, "至少我有图纸", "chorus"),
            (7.50, "也为上电感动", "chorus"),
            (10.50, "原来点亮的起点", "chorus"),
            (13.25, "就在我手心里面", "chorus"),
            (15.94, "只要我敢去闯", "chorus"),
            (18.36, "线缆排成彩虹", "chorus"),
            (21.69, "在无尘的机房", "chorus"),
            (24.06, "所有的灯都点亮", "chorus"),
            (26.56, "至少我有战友", "chorus"),
            (29.19, "也为结班感动", "chorus"),
            (32.25, "原来成长的起点", "chorus"),
            (35.06, "就藏在我心里面", "chorus"),
            (37.75, "只要我敢去闯", "chorus"),
            (40.19, "云端就有彩虹", "chorus"),
            (43.62, "在我的天空", "hook"),
            (47.00, "十一天 结班快乐 这是我们的天空", "tag"),
        ],
    },
]

# TTS 声部配置: (voice, rate_pct, pitch_hz)
VOICES = {
    "rap":     ("zh-CN-YunjianNeural",  "+14%", "+0Hz"),   # 主歌说唱：成熟男声
    "rap2":    ("zh-CN-YunxiNeural",    "+8%",  "+2Hz"),   # 开场Hook：阳光男声
    "chorus":  ("zh-CN-XiaoxiaoNeural", "-6%",  "+2Hz"),   # 副歌主唱：女声
    "chorus2": ("zh-CN-XiaoxiaoNeural", "-4%",  "+0Hz"),   # 桥段：女声
    "hook":    ("zh-CN-YunyangNeural",  "-10%", "-2Hz"),   # 副歌钩子：浑厚男声
    "eng":     ("en-US-AriaNeural",     "-4%",  "+0Hz"),   # 英文Hook：女声
    "tag":     ("zh-CN-YunyangNeural",  "-18%", "-3Hz"),   # 结尾彩蛋：低沉男声
}

# 课程内容 → 歌词行 映射（写进 README 用）
CURRICULUM_MAP = [
    ("Day01", "军训 / IT服务器与Atlas产品基础 / 集成化设计与勘测研讨 / 实践场景勘测评审",
     "军训的口号喊醒清晨六点的操场 / 服务器存储和交换机写进我脑海 / Atlas的算力点亮AI的向往 / 集成化的勘测图纸画满了理想"),
    ("Day02", "存储与交换机产品 / 华为云组网方案 / 设备上架安装 / 示范站参观 / 项目经营管理初阶",
     "示范站的参观让我看见了远方 / 华为云组网把万物连成了海洋 / 项目经营的账本我慢慢在成长"),
    ("Day03", "设备安装&线缆布放 / 质量验收标准 / 上电质检",
     "设备上架螺丝每一颗都要拧响 / 线缆布放横平竖直像列队一样 / 质检验收的标准刻在我的心上 / 上电的瞬间风扇歌唱灯光闪亮"),
    ("Day04", "数据中心概述 / 微模块监控系统 / ECC800 Pro配置联调",
     "ECC800守着机房夜晚的安康 / 微模块的冷通道藏着凉凉的风"),
    ("Day05", "虚拟化技术 / FusionCompute / OceanStor DeviceManager对接",
     "FusionCompute把资源练成钢 / OceanStor装得下我所有的梦想"),
    ("Day06", "氛围建设 / 自习 / 团建",
     "hello hello 风扇在为我歌唱"),
    ("Day07", "华为云Stack基础 / 计算云服务 / 扩容勘测 / 阶段一考试",
     "考卷在为我等待"),
    ("Day08", "存储/网络云服务&RDS / 云运维 / 柴火灶",
     "hello hello 柴火灶还飘着香"),
    ("Day09", "FusionCube方案 / 安装上架 / 线缆布放 / 标签制作粘贴",
     "设备上架螺丝每一颗都要拧响 / 线缆排成彩虹"),
    ("Day10", "FusionCube质检验收 / 初始化配置 / 角色考核练习",
     "质检验收的标准刻在我的心上"),
    ("Day11", "公有云业务调测 / 角色考核 / 阶段二考核 / 结班典礼",
     "在那结班的舞台 / 找到属于我的岗 / 十一天 结班快乐 这是我们的天空"),
]

SONG_TITLE = "我的天空（硬装训练营改编版）"
