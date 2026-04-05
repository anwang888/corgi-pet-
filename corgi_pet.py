#!/usr/bin/env python3
"""柯基桌面宠物 - Corgi Desktop Pet
一只可以在桌面上拖动的柯基小狗，拖动时会教你背单词并汪汪叫！
"""

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('PangoCairo', '1.0')
from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo
import cairo
import json
import math
import os
import random
import struct
import subprocess
import sys
import time
import wave
from datetime import datetime

# Resource paths (handle PyInstaller bundling)
if getattr(sys, 'frozen', False):
    _BUNDLE_DIR = sys._MEIPASS  # PyInstaller temp dir
    _APP_DIR = os.path.dirname(sys.executable)  # exe directory for state
else:
    _BUNDLE_DIR = os.path.dirname(os.path.abspath(__file__))
    _APP_DIR = _BUNDLE_DIR

BARK_FILE = os.path.join(_APP_DIR, "bark.wav")
WORDS_FILE = os.path.join(_APP_DIR, "words.json")
CORGI_IMG_FILE = os.path.join(_BUNDLE_DIR, "corgi.png")
STATE_FILE = os.path.join(_APP_DIR, "state.json")

COSTUME_OPTIONS = ["none", "hat", "sunglasses", "scarf", "full"]
IDLE_TIMEOUT = 300  # 5 minutes to sleep

PET_W = 220
PET_H = 300
MIN_SCALE = 0.3
MAX_SCALE = 3.0
CORGI_IMG_SIZE = 160
CORGI_IMG_X = (PET_W - CORGI_IMG_SIZE) // 2
CORGI_IMG_Y = 120

# Eye/ear positions (relative to scaled image)
EYE_LX = int(CORGI_IMG_SIZE * 0.38)
EYE_RX = int(CORGI_IMG_SIZE * 0.62)
EYE_CY = int(CORGI_IMG_SIZE * 0.35)
EYE_RADIUS = 10
EAR_LX = int(CORGI_IMG_SIZE * 0.15)
EAR_RX = int(CORGI_IMG_SIZE * 0.85)
EAR_TY = int(CORGI_IMG_SIZE * 0.15)
EAR_W = 18
EAR_H = 22

# === Colors (RGBA) ===
C_ORANGE   = (0.91, 0.60, 0.37, 1.0)
C_DK_ORANGE = (0.78, 0.45, 0.22, 1.0)
C_WHITE    = (1.0, 1.0, 1.0, 1.0)
C_BLACK    = (0.0, 0.0, 0.0, 1.0)
C_PINK     = (1.0, 0.71, 0.76, 1.0)
C_NOSE     = (0.2, 0.15, 0.15, 1.0)
C_COLLAR   = (0.2, 0.5, 0.85, 1.0)

# === Word Database (200 words) ===
DEFAULT_WORDS = [
    {"word": "abandon", "phonetic": "/əˈbændən/", "meaning": "放弃"},
    {"word": "ability", "phonetic": "/əˈbɪləti/", "meaning": "能力"},
    {"word": "absorb", "phonetic": "/əbˈzɔːrb/", "meaning": "吸收"},
    {"word": "abstract", "phonetic": "/ˈæbstrækt/", "meaning": "抽象的"},
    {"word": "achieve", "phonetic": "/əˈtʃiːv/", "meaning": "实现"},
    {"word": "adapt", "phonetic": "/əˈdæpt/", "meaning": "适应"},
    {"word": "admire", "phonetic": "/ədˈmaɪər/", "meaning": "钦佩"},
    {"word": "adopt", "phonetic": "/əˈdɒpt/", "meaning": "采纳；收养"},
    {"word": "adventure", "phonetic": "/ədˈventʃər/", "meaning": "冒险"},
    {"word": "afford", "phonetic": "/əˈfɔːrd/", "meaning": "负担得起"},
    {"word": "aggressive", "phonetic": "/əˈɡresɪv/", "meaning": "好斗的"},
    {"word": "ambitious", "phonetic": "/æmˈbɪʃəs/", "meaning": "有抱负的"},
    {"word": "analyze", "phonetic": "/ˈænəlaɪz/", "meaning": "分析"},
    {"word": "ancient", "phonetic": "/ˈeɪnʃənt/", "meaning": "古老的"},
    {"word": "appreciate", "phonetic": "/əˈpriːʃieɪt/", "meaning": "欣赏；感激"},
    {"word": "approach", "phonetic": "/əˈproʊtʃ/", "meaning": "接近；方法"},
    {"word": "appropriate", "phonetic": "/əˈproʊpriət/", "meaning": "适当的"},
    {"word": "attempt", "phonetic": "/əˈtempt/", "meaning": "尝试"},
    {"word": "attract", "phonetic": "/əˈtrækt/", "meaning": "吸引"},
    {"word": "balance", "phonetic": "/ˈbæləns/", "meaning": "平衡"},
    {"word": "barrier", "phonetic": "/ˈbæriər/", "meaning": "障碍"},
    {"word": "benefit", "phonetic": "/ˈbenɪfɪt/", "meaning": "利益；好处"},
    {"word": "brilliant", "phonetic": "/ˈbrɪliənt/", "meaning": "杰出的"},
    {"word": "campaign", "phonetic": "/kæmˈpeɪn/", "meaning": "运动；战役"},
    {"word": "capable", "phonetic": "/ˈkeɪpəbl/", "meaning": "有能力的"},
    {"word": "capture", "phonetic": "/ˈkæptʃər/", "meaning": "捕获"},
    {"word": "celebrate", "phonetic": "/ˈselɪbreɪt/", "meaning": "庆祝"},
    {"word": "challenge", "phonetic": "/ˈtʃælɪndʒ/", "meaning": "挑战"},
    {"word": "character", "phonetic": "/ˈkærəktər/", "meaning": "角色；性格"},
    {"word": "collapse", "phonetic": "/kəˈlæps/", "meaning": "崩溃"},
    {"word": "combine", "phonetic": "/kəmˈbaɪn/", "meaning": "结合"},
    {"word": "comfort", "phonetic": "/ˈkʌmfərt/", "meaning": "舒适；安慰"},
    {"word": "commitment", "phonetic": "/kəˈmɪtmənt/", "meaning": "承诺"},
    {"word": "communicate", "phonetic": "/kəˈmjuːnɪkeɪt/", "meaning": "沟通"},
    {"word": "companion", "phonetic": "/kəmˈpænjən/", "meaning": "同伴"},
    {"word": "compete", "phonetic": "/kəmˈpiːt/", "meaning": "竞争"},
    {"word": "concentrate", "phonetic": "/ˈkɒnsntreɪt/", "meaning": "集中"},
    {"word": "confident", "phonetic": "/ˈkɒnfɪdənt/", "meaning": "自信的"},
    {"word": "conflict", "phonetic": "/ˈkɒnflɪkt/", "meaning": "冲突"},
    {"word": "conquer", "phonetic": "/ˈkɒŋkər/", "meaning": "征服"},
    {"word": "consider", "phonetic": "/kənˈsɪdər/", "meaning": "考虑"},
    {"word": "consistent", "phonetic": "/kənˈsɪstənt/", "meaning": "一致的"},
    {"word": "contribute", "phonetic": "/kənˈtrɪbjuːt/", "meaning": "贡献"},
    {"word": "convenient", "phonetic": "/kənˈviːniənt/", "meaning": "方便的"},
    {"word": "convince", "phonetic": "/kənˈvɪns/", "meaning": "说服"},
    {"word": "courage", "phonetic": "/ˈkʌrɪdʒ/", "meaning": "勇气"},
    {"word": "creative", "phonetic": "/kriˈeɪtɪv/", "meaning": "创造性的"},
    {"word": "crucial", "phonetic": "/ˈkruːʃəl/", "meaning": "关键的"},
    {"word": "curiosity", "phonetic": "/ˌkjʊriˈɒsəti/", "meaning": "好奇心"},
    {"word": "deadline", "phonetic": "/ˈdedlaɪn/", "meaning": "截止日期"},
    {"word": "debate", "phonetic": "/dɪˈbeɪt/", "meaning": "辩论"},
    {"word": "decade", "phonetic": "/ˈdekeɪd/", "meaning": "十年"},
    {"word": "decline", "phonetic": "/dɪˈklaɪn/", "meaning": "下降；拒绝"},
    {"word": "defeat", "phonetic": "/dɪˈfiːt/", "meaning": "打败"},
    {"word": "defend", "phonetic": "/dɪˈfend/", "meaning": "防御"},
    {"word": "define", "phonetic": "/dɪˈfaɪn/", "meaning": "定义"},
    {"word": "demonstrate", "phonetic": "/ˈdemənstreɪt/", "meaning": "证明；演示"},
    {"word": "deserve", "phonetic": "/dɪˈzɜːrv/", "meaning": "值得"},
    {"word": "desire", "phonetic": "/dɪˈzaɪər/", "meaning": "渴望"},
    {"word": "determine", "phonetic": "/dɪˈtɜːrmɪn/", "meaning": "决定"},
    {"word": "devote", "phonetic": "/dɪˈvoʊt/", "meaning": "致力于"},
    {"word": "discover", "phonetic": "/dɪˈskʌvər/", "meaning": "发现"},
    {"word": "distinguish", "phonetic": "/dɪˈstɪŋɡwɪʃ/", "meaning": "区分"},
    {"word": "distribute", "phonetic": "/dɪˈstrɪbjuːt/", "meaning": "分发"},
    {"word": "domestic", "phonetic": "/dəˈmestɪk/", "meaning": "国内的"},
    {"word": "dominate", "phonetic": "/ˈdɒmɪneɪt/", "meaning": "支配"},
    {"word": "dramatic", "phonetic": "/drəˈmætɪk/", "meaning": "戏剧性的"},
    {"word": "eager", "phonetic": "/ˈiːɡər/", "meaning": "渴望的"},
    {"word": "economy", "phonetic": "/ɪˈkɒnəmi/", "meaning": "经济"},
    {"word": "efficient", "phonetic": "/ɪˈfɪʃənt/", "meaning": "高效的"},
    {"word": "eliminate", "phonetic": "/ɪˈlɪmɪneɪt/", "meaning": "消除"},
    {"word": "embrace", "phonetic": "/ɪmˈbreɪs/", "meaning": "拥抱"},
    {"word": "emerge", "phonetic": "/ɪˈmɜːrdʒ/", "meaning": "出现"},
    {"word": "emotion", "phonetic": "/ɪˈmoʊʃən/", "meaning": "情感"},
    {"word": "emphasize", "phonetic": "/ˈemfəsaɪz/", "meaning": "强调"},
    {"word": "encounter", "phonetic": "/ɪnˈkaʊntər/", "meaning": "遭遇"},
    {"word": "encourage", "phonetic": "/ɪnˈkʌrɪdʒ/", "meaning": "鼓励"},
    {"word": "enormous", "phonetic": "/ɪˈnɔːrməs/", "meaning": "巨大的"},
    {"word": "enthusiasm", "phonetic": "/ɪnˈθjuːziæzəm/", "meaning": "热情"},
    {"word": "essential", "phonetic": "/ɪˈsenʃəl/", "meaning": "必要的"},
    {"word": "establish", "phonetic": "/ɪˈstæblɪʃ/", "meaning": "建立"},
    {"word": "evaluate", "phonetic": "/ɪˈvæljueɪt/", "meaning": "评估"},
    {"word": "evidence", "phonetic": "/ˈevɪdəns/", "meaning": "证据"},
    {"word": "evolve", "phonetic": "/ɪˈvɒlv/", "meaning": "进化"},
    {"word": "exceed", "phonetic": "/ɪkˈsiːd/", "meaning": "超过"},
    {"word": "exchange", "phonetic": "/ɪksˈtʃeɪndʒ/", "meaning": "交换"},
    {"word": "expand", "phonetic": "/ɪkˈspænd/", "meaning": "扩展"},
    {"word": "explore", "phonetic": "/ɪkˈsplɔːr/", "meaning": "探索"},
    {"word": "extend", "phonetic": "/ɪkˈstend/", "meaning": "延伸"},
    {"word": "facilitate", "phonetic": "/fəˈsɪlɪteɪt/", "meaning": "促进"},
    {"word": "faithful", "phonetic": "/ˈfeɪθfəl/", "meaning": "忠诚的"},
    {"word": "fascinate", "phonetic": "/ˈfæsɪneɪt/", "meaning": "迷住"},
    {"word": "feature", "phonetic": "/ˈfiːtʃər/", "meaning": "特征"},
    {"word": "flexible", "phonetic": "/ˈfleksəbl/", "meaning": "灵活的"},
    {"word": "flourish", "phonetic": "/ˈflʌrɪʃ/", "meaning": "繁荣"},
    {"word": "forecast", "phonetic": "/ˈfɔːrkæst/", "meaning": "预测"},
    {"word": "fortune", "phonetic": "/ˈfɔːrtʃuːn/", "meaning": "财富；运气"},
    {"word": "fragile", "phonetic": "/ˈfrædʒaɪl/", "meaning": "脆弱的"},
    {"word": "frequent", "phonetic": "/ˈfriːkwənt/", "meaning": "频繁的"},
    {"word": "fulfill", "phonetic": "/fʊlˈfɪl/", "meaning": "实现"},
    {"word": "fundamental", "phonetic": "/ˌfʌndəˈmentəl/", "meaning": "基本的"},
    {"word": "generous", "phonetic": "/ˈdʒenərəs/", "meaning": "慷慨的"},
    {"word": "genuine", "phonetic": "/ˈdʒenjuɪn/", "meaning": "真正的"},
    {"word": "gesture", "phonetic": "/ˈdʒestʃər/", "meaning": "手势"},
    {"word": "glimpse", "phonetic": "/ɡlɪmps/", "meaning": "一瞥"},
    {"word": "gradual", "phonetic": "/ˈɡrædʒuəl/", "meaning": "逐渐的"},
    {"word": "guarantee", "phonetic": "/ˌɡærənˈtiː/", "meaning": "保证"},
    {"word": "harmony", "phonetic": "/ˈhɑːrməni/", "meaning": "和谐"},
    {"word": "hesitate", "phonetic": "/ˈhezɪteɪt/", "meaning": "犹豫"},
    {"word": "horizon", "phonetic": "/həˈraɪzn/", "meaning": "地平线"},
    {"word": "humble", "phonetic": "/ˈhʌmbl/", "meaning": "谦虚的"},
    {"word": "identify", "phonetic": "/aɪˈdentɪfaɪ/", "meaning": "识别"},
    {"word": "illustrate", "phonetic": "/ˈɪləstreɪt/", "meaning": "说明"},
    {"word": "imagine", "phonetic": "/ɪˈmædʒɪn/", "meaning": "想象"},
    {"word": "immediate", "phonetic": "/ɪˈmiːdiət/", "meaning": "立即的"},
    {"word": "impact", "phonetic": "/ˈɪmpækt/", "meaning": "影响"},
    {"word": "implement", "phonetic": "/ˈɪmplɪment/", "meaning": "实施"},
    {"word": "improve", "phonetic": "/ɪmˈpruːv/", "meaning": "改善"},
    {"word": "incident", "phonetic": "/ˈɪnsɪdənt/", "meaning": "事件"},
    {"word": "indicate", "phonetic": "/ˈɪndɪkeɪt/", "meaning": "表明"},
    {"word": "influence", "phonetic": "/ˈɪnfluəns/", "meaning": "影响"},
    {"word": "initial", "phonetic": "/ɪˈnɪʃəl/", "meaning": "最初的"},
    {"word": "innocent", "phonetic": "/ˈɪnəsənt/", "meaning": "无辜的"},
    {"word": "inspire", "phonetic": "/ɪnˈspaɪər/", "meaning": "激励"},
    {"word": "integrate", "phonetic": "/ˈɪntɪɡreɪt/", "meaning": "整合"},
    {"word": "intention", "phonetic": "/ɪnˈtenʃən/", "meaning": "意图"},
    {"word": "investigate", "phonetic": "/ɪnˈvestɪɡeɪt/", "meaning": "调查"},
    {"word": "involve", "phonetic": "/ɪnˈvɒlv/", "meaning": "涉及"},
    {"word": "isolate", "phonetic": "/ˈaɪsəleɪt/", "meaning": "隔离"},
    {"word": "justify", "phonetic": "/ˈdʒʌstɪfaɪ/", "meaning": "证明正当"},
    {"word": "knowledge", "phonetic": "/ˈnɒlɪdʒ/", "meaning": "知识"},
    {"word": "launch", "phonetic": "/lɔːntʃ/", "meaning": "发射；启动"},
    {"word": "liberty", "phonetic": "/ˈlɪbərti/", "meaning": "自由"},
    {"word": "maintain", "phonetic": "/meɪnˈteɪn/", "meaning": "维持"},
    {"word": "mature", "phonetic": "/məˈtʃʊər/", "meaning": "成熟的"},
    {"word": "miracle", "phonetic": "/ˈmɪrəkl/", "meaning": "奇迹"},
    {"word": "moderate", "phonetic": "/ˈmɒdərət/", "meaning": "适度的"},
    {"word": "motivate", "phonetic": "/ˈmoʊtɪveɪt/", "meaning": "激励"},
    {"word": "neglect", "phonetic": "/nɪˈɡlekt/", "meaning": "忽视"},
    {"word": "negotiate", "phonetic": "/nɪˈɡoʊʃieɪt/", "meaning": "谈判"},
    {"word": "obstacle", "phonetic": "/ˈɒbstəkl/", "meaning": "障碍"},
    {"word": "obtain", "phonetic": "/əbˈteɪn/", "meaning": "获得"},
    {"word": "obvious", "phonetic": "/ˈɒbviəs/", "meaning": "明显的"},
    {"word": "opportunity", "phonetic": "/ˌɒpərˈtjuːnəti/", "meaning": "机会"},
    {"word": "overcome", "phonetic": "/ˌoʊvərˈkʌm/", "meaning": "克服"},
    {"word": "participate", "phonetic": "/pɑːrˈtɪsɪpeɪt/", "meaning": "参与"},
    {"word": "passion", "phonetic": "/ˈpæʃən/", "meaning": "热情"},
    {"word": "patience", "phonetic": "/ˈpeɪʃəns/", "meaning": "耐心"},
    {"word": "perceive", "phonetic": "/pərˈsiːv/", "meaning": "感知"},
    {"word": "permanent", "phonetic": "/ˈpɜːrmənənt/", "meaning": "永久的"},
    {"word": "perspective", "phonetic": "/pərˈspektɪv/", "meaning": "观点"},
    {"word": "phenomenon", "phonetic": "/fɪˈnɒmɪnən/", "meaning": "现象"},
    {"word": "pioneer", "phonetic": "/ˌpaɪəˈnɪər/", "meaning": "先驱"},
    {"word": "potential", "phonetic": "/pəˈtenʃəl/", "meaning": "潜力"},
    {"word": "preserve", "phonetic": "/prɪˈzɜːrv/", "meaning": "保存"},
    {"word": "prevail", "phonetic": "/prɪˈveɪl/", "meaning": "盛行"},
    {"word": "privilege", "phonetic": "/ˈprɪvəlɪdʒ/", "meaning": "特权"},
    {"word": "profound", "phonetic": "/prəˈfaʊnd/", "meaning": "深刻的"},
    {"word": "promote", "phonetic": "/prəˈmoʊt/", "meaning": "促进；晋升"},
    {"word": "propose", "phonetic": "/prəˈpoʊz/", "meaning": "提议"},
    {"word": "prospect", "phonetic": "/ˈprɒspekt/", "meaning": "前景"},
    {"word": "pursue", "phonetic": "/pərˈsjuː/", "meaning": "追求"},
    {"word": "recommend", "phonetic": "/ˌrekəˈmend/", "meaning": "推荐"},
    {"word": "recover", "phonetic": "/rɪˈkʌvər/", "meaning": "恢复"},
    {"word": "reflect", "phonetic": "/rɪˈflekt/", "meaning": "反映；反射"},
    {"word": "reform", "phonetic": "/rɪˈfɔːrm/", "meaning": "改革"},
    {"word": "relevant", "phonetic": "/ˈreləvənt/", "meaning": "相关的"},
    {"word": "reliable", "phonetic": "/rɪˈlaɪəbl/", "meaning": "可靠的"},
    {"word": "remarkable", "phonetic": "/rɪˈmɑːrkəbl/", "meaning": "非凡的"},
    {"word": "represent", "phonetic": "/ˌreprɪˈzent/", "meaning": "代表"},
    {"word": "reputation", "phonetic": "/ˌrepjuˈteɪʃən/", "meaning": "名声"},
    {"word": "resemble", "phonetic": "/rɪˈzembl/", "meaning": "类似"},
    {"word": "resign", "phonetic": "/rɪˈzaɪn/", "meaning": "辞职"},
    {"word": "resist", "phonetic": "/rɪˈzɪst/", "meaning": "抵抗"},
    {"word": "resolve", "phonetic": "/rɪˈzɒlv/", "meaning": "解决"},
    {"word": "resource", "phonetic": "/rɪˈsɔːrs/", "meaning": "资源"},
    {"word": "respond", "phonetic": "/rɪˈspɒnd/", "meaning": "回应"},
    {"word": "restore", "phonetic": "/rɪˈstɔːr/", "meaning": "恢复"},
    {"word": "restrict", "phonetic": "/rɪˈstrɪkt/", "meaning": "限制"},
    {"word": "reveal", "phonetic": "/rɪˈviːl/", "meaning": "揭示"},
    {"word": "sacrifice", "phonetic": "/ˈsækrɪfaɪs/", "meaning": "牺牲"},
    {"word": "secure", "phonetic": "/sɪˈkjʊər/", "meaning": "安全的"},
    {"word": "significant", "phonetic": "/sɪɡˈnɪfɪkənt/", "meaning": "重要的"},
    {"word": "sincere", "phonetic": "/sɪnˈsɪər/", "meaning": "真诚的"},
    {"word": "sufficient", "phonetic": "/səˈfɪʃənt/", "meaning": "足够的"},
    {"word": "superior", "phonetic": "/suːˈpɪriər/", "meaning": "优越的"},
    {"word": "sustain", "phonetic": "/səˈsteɪn/", "meaning": "维持"},
    {"word": "symbol", "phonetic": "/ˈsɪmbl/", "meaning": "符号；象征"},
    {"word": "sympathy", "phonetic": "/ˈsɪmpəθi/", "meaning": "同情"},
    {"word": "technique", "phonetic": "/tekˈniːk/", "meaning": "技术"},
    {"word": "temporary", "phonetic": "/ˈtempəreri/", "meaning": "临时的"},
    {"word": "tendency", "phonetic": "/ˈtendənsi/", "meaning": "趋势"},
    {"word": "thorough", "phonetic": "/ˈθʌrə/", "meaning": "彻底的"},
    {"word": "threaten", "phonetic": "/ˈθretn/", "meaning": "威胁"},
    {"word": "tolerance", "phonetic": "/ˈtɒlərəns/", "meaning": "宽容"},
    {"word": "transform", "phonetic": "/trænsˈfɔːrm/", "meaning": "转变"},
    {"word": "tremendous", "phonetic": "/trɪˈmendəs/", "meaning": "巨大的"},
    {"word": "ultimate", "phonetic": "/ˈʌltɪmət/", "meaning": "最终的"},
    {"word": "undertake", "phonetic": "/ˌʌndərˈteɪk/", "meaning": "承担"},
    {"word": "unique", "phonetic": "/juˈniːk/", "meaning": "独特的"},
    {"word": "vanish", "phonetic": "/ˈvænɪʃ/", "meaning": "消失"},
    {"word": "venture", "phonetic": "/ˈventʃər/", "meaning": "冒险"},
    {"word": "version", "phonetic": "/ˈvɜːrʒən/", "meaning": "版本"},
    {"word": "virtue", "phonetic": "/ˈvɜːrtʃuː/", "meaning": "美德"},
    {"word": "visible", "phonetic": "/ˈvɪzəbl/", "meaning": "可见的"},
    {"word": "volunteer", "phonetic": "/ˌvɒlənˈtɪər/", "meaning": "志愿者"},
    {"word": "welfare", "phonetic": "/ˈwelfeər/", "meaning": "福利"},
    {"word": "widespread", "phonetic": "/ˈwaɪdspred/", "meaning": "广泛的"},
    {"word": "withdraw", "phonetic": "/wɪðˈdrɔː/", "meaning": "撤回"},
    {"word": "witness", "phonetic": "/ˈwɪtnəs/", "meaning": "目击者"},
]


# === Sound Generation ===
def generate_bark():
    """Generate dog bark WAV sound (two woofs)"""
    sr = 22050

    def bark_tone(duration, freq):
        result = []
        n = int(sr * duration)
        for i in range(n):
            t = i / sr
            attack = min(1.0, t / 0.005) if t < 0.005 else 1.0
            decay = math.exp(-(t - 0.005) / (duration * 0.25))
            env = attack * decay
            val = (math.sin(2 * math.pi * freq * t) * 0.5 +
                   math.sin(2 * math.pi * freq * 1.5 * t) * 0.3 +
                   math.sin(2 * math.pi * freq * 2.5 * t) * 0.15 +
                   math.sin(2 * math.pi * freq * 0.5 * t) * 0.05)
            noise = (random.random() * 2 - 1) * 0.15
            sample = int(32767 * 0.6 * env * (val + noise))
            result.append(max(-32768, min(32767, sample)))
        return result

    samples = []
    samples.extend(bark_tone(0.14, 750))
    samples.extend([0] * int(sr * 0.18))
    samples.extend(bark_tone(0.11, 900))
    samples.extend([0] * int(sr * 0.1))

    with wave.open(BARK_FILE, 'w') as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(sr)
        f.writeframes(struct.pack(f'<{len(samples)}h', *samples))


# === Drawing Helpers ===
def draw_rounded_rect(cr, x, y, w, h, r):
    cr.move_to(x + r, y)
    cr.arc(x + w - r, y, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


def load_corgi_image():
    """Load and scale the corgi PNG image, create flattened (white-backed) surface + outline mask"""
    if not os.path.exists(CORGI_IMG_FILE):
        return None, None
    from PIL import Image as PILImage, ImageDraw as PILImageDraw
    import io

    pil_img = PILImage.open(CORGI_IMG_FILE).convert('RGBA')
    pil_img = pil_img.resize((CORGI_IMG_SIZE, CORGI_IMG_SIZE), PILImage.LANCZOS)

    # Hard-edge mask: alpha > threshold -> 255, else 0
    alpha = pil_img.getchannel('A')
    hard_mask = alpha.point(lambda a: 255 if a > 10 else 0)

    # Close small gaps in outline (dilate then erode)
    from PIL import ImageFilter
    closed_mask = hard_mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))

    # Fill interior holes by flood-filling exterior from edges
    w, h = closed_mask.size
    flood = closed_mask.copy()
    for x in range(w):
        for edge_y in (0, h - 1):
            if flood.getpixel((x, edge_y)) == 0:
                PILImageDraw.floodfill(flood, (x, edge_y), 128)
    for y in range(h):
        for edge_x in (0, w - 1):
            if flood.getpixel((edge_x, y)) == 0:
                PILImageDraw.floodfill(flood, (edge_x, y), 128)
    # 128 = exterior (transparent), 255 = corgi, 0 = interior hole -> fill
    filled_mask = flood.point(lambda p: 0 if p == 128 else 255)

    # Flattened image: composite onto white background, then apply filled mask
    white_bg = PILImage.new('RGBA', (CORGI_IMG_SIZE, CORGI_IMG_SIZE), (255, 255, 255, 255))
    white_bg.paste(pil_img, mask=alpha)
    white_bg.putalpha(filled_mask)

    # Save flattened as main surface
    buf = io.BytesIO()
    white_bg.save(buf, format='PNG')
    buf.seek(0)
    img_surface = cairo.ImageSurface.create_from_png(buf)
    img_surface.flush()

    # White silhouette mask (for shadow)
    mask_img = PILImage.new('RGBA', (CORGI_IMG_SIZE, CORGI_IMG_SIZE), (0, 0, 0, 0))
    mask_img.paste((255, 255, 255, 255), mask=filled_mask)
    buf2 = io.BytesIO()
    mask_img.save(buf2, format='PNG')
    buf2.seek(0)
    mask_surface = cairo.ImageSurface.create_from_png(buf2)
    mask_surface.flush()

    return img_surface, mask_surface


def draw_corgi(cr, corgi_surface, mask_surface, blink=False, bounce_offset=0):
    """Draw the corgi image with animation overlays"""
    if corgi_surface and mask_surface:
        y = CORGI_IMG_Y + bounce_offset
        # Shadow outline (mask shifted slightly)
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            cr.set_source_surface(mask_surface, CORGI_IMG_X + dx, y + dy)
            cr.paint_with_alpha(0.15)
        # Flattened corgi image (already has white backing baked in)
        cr.set_source_surface(corgi_surface, CORGI_IMG_X, y)
        cr.paint()

        # --- Animated overlays ---
        if blink:
            # Closed eyes: white patch + curved line
            for ex in (EYE_LX, EYE_RX):
                px = CORGI_IMG_X + ex
                py = y + EYE_CY
                cr.set_source_rgba(1.0, 1.0, 1.0, 1.0)
                cr.arc(px, py, EYE_RADIUS, 0, 2 * math.pi)
                cr.fill()
                cr.set_source_rgba(0.15, 0.1, 0.1, 1.0)
                cr.set_line_width(2)
                cr.arc(px, py, 5, math.pi * 0.15, math.pi * 0.85)
                cr.stroke()


def draw_bubble(cr, word_data, alpha=1.0):
    """Draw word bubble above corgi"""
    if not word_data:
        return

    word = word_data["word"]
    phonetic = word_data["phonetic"]
    meaning = word_data["meaning"]

    bx, by = 10, 5
    bw, bh = 200, 95

    # Bubble background
    cr.set_source_rgba(1.0, 1.0, 1.0, 0.92 * alpha)
    draw_rounded_rect(cr, bx, by, bw, bh, 15)
    cr.fill()

    # Bubble border
    cr.set_source_rgba(0.8, 0.6, 0.4, 0.8 * alpha)
    cr.set_line_width(2)
    draw_rounded_rect(cr, bx, by, bw, bh, 15)
    cr.stroke()

    # Triangle pointer
    cr.set_source_rgba(1.0, 1.0, 1.0, 0.92 * alpha)
    cr.move_to(95, by + bh)
    cr.line_to(105, by + bh)
    cr.line_to(100, by + bh + 12)
    cr.close_path()
    cr.fill()
    cr.set_source_rgba(0.8, 0.6, 0.4, 0.8 * alpha)
    cr.set_line_width(2)
    cr.move_to(95, by + bh)
    cr.line_to(100, by + bh + 12)
    cr.line_to(105, by + bh)
    cr.stroke()

    # Word text
    layout = PangoCairo.create_layout(cr)
    layout.set_text(word, -1)
    layout.set_font_description(Pango.FontDescription("Sans Bold 18"))
    layout.set_width(bw * Pango.SCALE)
    layout.set_alignment(Pango.Alignment.CENTER)
    cr.set_source_rgba(0.2, 0.3, 0.5, alpha)
    cr.move_to(bx, by + 5)
    PangoCairo.show_layout(cr, layout)

    # Phonetic
    layout2 = PangoCairo.create_layout(cr)
    layout2.set_text(phonetic, -1)
    layout2.set_font_description(Pango.FontDescription("Sans Italic 12"))
    layout2.set_width(bw * Pango.SCALE)
    layout2.set_alignment(Pango.Alignment.CENTER)
    cr.set_source_rgba(0.4, 0.4, 0.5, alpha)
    cr.move_to(bx, by + 32)
    PangoCairo.show_layout(cr, layout2)

    # Chinese meaning
    layout3 = PangoCairo.create_layout(cr)
    layout3.set_text(meaning, -1)
    layout3.set_font_description(Pango.FontDescription("Sans 15"))
    layout3.set_width(bw * Pango.SCALE)
    layout3.set_alignment(Pango.Alignment.CENTER)
    cr.set_source_rgba(0.6, 0.3, 0.1, alpha)
    cr.move_to(bx, by + 58)
    PangoCairo.show_layout(cr, layout3)



# === Main Application ===
class CorgiPet:
    def __init__(self):
        self.word_index = 0
        self.is_blinking = False
        self.dragging = False
        self.showing_word = False
        self.current_word = None
        self.word_alpha = 0.0
        self.word_fading = False
        self.pos_x = 100
        self.pos_y = 100
        self.bounce_offset = 0
        self.scale = 1.0
        self.right_drag_start_y = None
        self.right_dragging = False

        # New state variables
        self.pet_state = "normal"
        self.state_timer = 0
        self.last_interaction_time = time.time()
        self.mood = 80.0
        self.hunger = 70.0
        self._last_stat_decay = time.time()
        self._last_save_time = 0
        self.is_dragging_active = False
        self.drag_anim_frame = 0
        self.last_click_time = 0
        self.long_press_timer_id = None
        self.particles = []
        self.happy_timer = 0
        self.costume = "none"
        self.is_nighttime = False
        self.review_mode = False
        self.review_queue = []
        self.review_index = 0
        self.review_showing_meaning = False
        self.word_mastery = {}
        self._original_ease = {}
        self.pomodoro_active = False
        self.pomodoro_phase = None
        self.pomodoro_start_time = 0
        self.pomodoro_focus_duration = 25 * 60
        self.pomodoro_break_duration = 5 * 60
        self.pomodoro_sessions = 0

        # Animation state
        self.bubble_scale = 0.0
        self.bubble_appearing = False
        self.flip_progress = 0.0  # 0=normal, 1=fully flipped
        self.flip_target = 0.0
        self._anim_interval = 50  # ms
        self._anim_timer_id = None

        # Init sequence
        self._ensure_files()
        self._load_words()
        self.corgi_surface, self.mask_surface = load_corgi_image()
        self._create_window()
        self._load_state()
        self._init_word_mastery()
        self._check_day_night()

        # Timers
        self._anim_timer_id = GLib.timeout_add(self._anim_interval, self._animate)
        GLib.timeout_add(random.randint(2000, 5000), self._blink_cycle)
        GLib.timeout_add(300000, self._save_state_throttled)

    # --- File / State ---

    def _ensure_files(self):
        if not os.path.exists(BARK_FILE):
            generate_bark()
        if not os.path.exists(WORDS_FILE):
            with open(WORDS_FILE, 'w', encoding='utf-8') as f:
                json.dump(DEFAULT_WORDS, f, ensure_ascii=False, indent=2)

    def _load_words(self):
        with open(WORDS_FILE, 'r', encoding='utf-8') as f:
            self.words = json.load(f)
        random.shuffle(self.words)

    def _load_state(self):
        if not os.path.exists(STATE_FILE):
            return
        try:
            with open(STATE_FILE, 'r', encoding='utf-8') as f:
                state = json.load(f)
            self.mood = state.get("mood", self.mood)
            self.hunger = state.get("hunger", self.hunger)
            self.word_index = state.get("word_index", self.word_index)
            self.scale = state.get("scale", self.scale)
            self.costume = state.get("costume", self.costume)
            self.word_mastery = state.get("word_mastery", {})
            self.pomodoro_sessions = state.get("pomodoro_sessions", 0)
            self.pos_x = state.get("pos_x", self.pos_x)
            self.pos_y = state.get("pos_y", self.pos_y)
        except Exception:
            pass

    def _save_state(self):
        # Save window position
        try:
            pos = self.window.get_position()
            self.pos_x, self.pos_y = pos[0], pos[1]
        except Exception:
            pass
        state = {
            "mood": self.mood,
            "hunger": self.hunger,
            "word_index": self.word_index,
            "scale": self.scale,
            "costume": self.costume,
            "word_mastery": self.word_mastery,
            "pomodoro_sessions": self.pomodoro_sessions,
            "pos_x": self.pos_x,
            "pos_y": self.pos_y,
        }
        tmp = STATE_FILE + ".tmp"
        try:
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(state, f, ensure_ascii=False, indent=2)
            os.rename(tmp, STATE_FILE)
        except Exception:
            pass

    def _save_state_throttled(self):
        now = time.time()
        if now - self._last_save_time > 300:
            self._save_state()
            self._last_save_time = now
        return True

    # --- Stats ---

    def _update_stats(self):
        now = time.time()
        dt = now - self._last_stat_decay
        self._last_stat_decay = now
        self.mood -= dt / 1200.0
        self.hunger -= dt / 1800.0
        self.mood = max(0.0, min(100.0, self.mood))
        self.hunger = max(0.0, min(100.0, self.hunger))

    def _feed_pet(self, widget=None):
        self.hunger = min(100.0, self.hunger + 30.0)
        self.mood = min(100.0, self.mood + 10.0)
        self._transition_to("happy")
        self.happy_timer = 60
        self._bounce_up()
        self._save_state()

    # --- State Machine ---

    def _transition_to(self, state):
        if state == self.pet_state:
            return
        old_state = self.pet_state
        self.pet_state = state
        self.state_timer = 0
        if state == "belly_up":
            self.flip_target = 1.0
        elif old_state == "belly_up":
            self.flip_target = 0.0

    def _check_idle(self):
        if self.pet_state in ("sleeping",):
            return
        timeout = 120 if self.is_nighttime else IDLE_TIMEOUT
        if time.time() - self.last_interaction_time > timeout:
            self._transition_to("sleeping")

    def _update_state_machine(self):
        self.state_timer += 1
        if self.pet_state == "running":
            self.drag_anim_frame += 1
        elif self.pet_state == "happy":
            self.happy_timer -= 1
            # Continuous gentle bounce
            self.bounce_offset = int(math.sin(self.state_timer * 0.15) * 6)
            # Occasional heart particles
            if self.state_timer % 12 == 0:
                cx = CORGI_IMG_X + CORGI_IMG_SIZE // 2
                cy = CORGI_IMG_Y + CORGI_IMG_SIZE // 3
                self._spawn_heart_particle(
                    cx + random.randint(-25, 25),
                    cy + random.randint(-20, 5)
                )
            if self.happy_timer <= 0:
                self.bounce_offset = 0
                self._transition_to("normal")
        elif self.pet_state == "belly_up":
            if self.state_timer > 60:  # ~3 seconds at 50ms ticks
                self._transition_to("normal")
        elif self.pet_state == "petting":
            if random.random() < 0.15:
                cx = CORGI_IMG_X + CORGI_IMG_SIZE // 2
                cy = CORGI_IMG_Y + CORGI_IMG_SIZE // 2
                self._spawn_heart_particle(
                    cx + random.randint(-30, 30),
                    cy + random.randint(-40, 0)
                )

    def _ensure_fast_anim(self):
        """Switch to fast animation rate if currently slow"""
        if self._anim_interval != 50:
            self._anim_interval = 50
            if self._anim_timer_id is not None:
                GLib.source_remove(self._anim_timer_id)
            self._anim_timer_id = GLib.timeout_add(50, self._animate)

    # --- Interaction ---

    def _on_press(self, widget, event):
        if event.button == 1:
            self.last_interaction_time = time.time()
            self._ensure_fast_anim()

            # Wake from sleep
            if self.pet_state == "sleeping":
                self._transition_to("normal")
                return True

            # Double-click detection
            if event.time - self.last_click_time < 400:
                self.last_click_time = 0
                self._transition_to("belly_up")
                self.state_timer = 0
                return True
            self.last_click_time = event.time

            # Head click check for long press / petting
            img_y = CORGI_IMG_Y + self.bounce_offset
            head_x = event.x / self.scale
            head_y = event.y / self.scale
            in_head = (CORGI_IMG_X <= head_x <= CORGI_IMG_X + CORGI_IMG_SIZE and
                       img_y <= head_y <= img_y + CORGI_IMG_SIZE * 0.5)
            if in_head and not self.is_dragging_active:
                # Head area: start long-press timer, defer drag
                self.long_press_timer_id = GLib.timeout_add(600, self._start_petting)
                self.is_dragging_active = False
            else:
                # Non-head: trigger word + drag
                if not self.pomodoro_active or self.pomodoro_phase == "break":
                    self._trigger_word()
                self.is_dragging_active = True
                self._transition_to("running")
                gdk_win = self.window.get_window()
                if gdk_win:
                    gdk_win.begin_move_drag(
                        event.button,
                        int(event.x_root),
                        int(event.y_root),
                        event.time,
                    )

        elif event.button == 3:
            self.right_drag_start_y = event.y_root
            self.right_dragging = False
        return True

    def _start_petting(self):
        self.is_dragging_active = False
        self._transition_to("petting")
        self.long_press_timer_id = None
        self.mood = min(100.0, self.mood + 5.0)
        return False

    def _on_release(self, widget, event):
        if event.button == 1:
            if self.long_press_timer_id is not None:
                # Long press didn't trigger (released early) -> trigger word for head click
                GLib.source_remove(self.long_press_timer_id)
                self.long_press_timer_id = None
                if not self.pomodoro_active or self.pomodoro_phase == "break":
                    self._trigger_word()
            self.is_dragging_active = False
            if self.pet_state == "running":
                self._transition_to("normal")
        elif event.button == 3:
            if not self.right_dragging:
                self.menu.popup_at_pointer(event)
            self.right_drag_start_y = None
            self.right_dragging = False
        return True

    # --- Motion / Scroll ---

    def _on_motion(self, widget, event):
        if event.state & Gdk.ModifierType.BUTTON3_MASK and self.right_drag_start_y is not None:
            dy = self.right_drag_start_y - event.y_root
            if not self.right_dragging and abs(dy) > 5:
                self.right_dragging = True
            if self.right_dragging:
                delta = dy * 0.005
                self.scale = max(MIN_SCALE, min(MAX_SCALE, self.scale + delta))
                self.right_drag_start_y = event.y_root
                self.window.resize(int(PET_W * self.scale), int(PET_H * self.scale))
                self.window.queue_draw()
        return True

    def _on_scroll(self, widget, event):
        if event.direction == Gdk.ScrollDirection.UP:
            delta = 0.1
        elif event.direction == Gdk.ScrollDirection.DOWN:
            delta = -0.1
        else:
            return True
        self.scale = max(MIN_SCALE, min(MAX_SCALE, self.scale + delta))
        self.window.resize(int(PET_W * self.scale), int(PET_H * self.scale))
        self.window.queue_draw()
        return True

    # --- Word Trigger ---

    def _trigger_word(self):
        if self.review_mode:
            if self.review_showing_meaning:
                pass
            else:
                self.review_showing_meaning = True
                self.window.queue_draw()
                return
        self.current_word = self.words[self.word_index % len(self.words)]
        self.word_index += 1
        self.showing_word = True
        self.word_alpha = 1.0
        self.word_fading = False
        self.bubble_scale = 0.0
        self.bubble_appearing = True
        self._bounce_up()
        self._spawn_sparkle_particles()
        self.mood = min(100.0, self.mood + 5.0)
        self.window.queue_draw()
        self._play_bark()
        GLib.timeout_add(5000, self._start_fade)

    def _bounce_up(self):
        self.bounce_offset = -8
        self.window.queue_draw()
        GLib.timeout_add(120, self._bounce_down)

    def _bounce_down(self):
        self.bounce_offset = 0
        self.window.queue_draw()
        return False

    def _start_fade(self):
        self.word_fading = True
        self._do_fade()
        return False

    def _do_fade(self):
        if not self.word_fading:
            return False
        self.word_alpha -= 0.1
        self.bubble_scale = max(0.0, self.bubble_scale - 0.06)
        if self.word_alpha <= 0:
            self.word_alpha = 0
            self.bubble_scale = 0.0
            self.showing_word = False
            self.word_fading = False
            self.window.queue_draw()
            return False
        self.window.queue_draw()
        GLib.timeout_add(50, self._do_fade)
        return False

    def _play_bark(self):
        if os.path.exists(BARK_FILE):
            try:
                if sys.platform == "win32":
                    import winsound
                    winsound.PlaySound(BARK_FILE, winsound.SND_FILENAME | winsound.SND_ASYNC)
                else:
                    subprocess.Popen(
                        ["aplay", "-q", BARK_FILE],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
            except Exception:
                pass

    # --- Drawing: Main ---

    def _on_draw(self, widget, cr):
        cr.set_source_rgba(0, 0, 0, 0)
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        cr.save()
        cr.scale(self.scale, self.scale)

        # Belly-up flip transform (animated)
        if self.flip_progress > 0.01:
            # flip_progress 0→0.5: squash to flat, 0.5→1.0: expand flipped
            sy = 1.0 - 2.0 * self.flip_progress  # 1→-1
            cr.translate(PET_W / 2, CORGI_IMG_Y + CORGI_IMG_SIZE / 2)
            cr.scale(1, sy)
            cr.translate(-PET_W / 2, -(CORGI_IMG_Y + CORGI_IMG_SIZE / 2))

        # Draw bubble (hide meaning in review mode when not showing)
        if self.showing_word and self.current_word and self.word_alpha > 0:
            # Bubble scale animation (pop in: 0→1.1→1.0)
            if self.bubble_scale > 0.01:
                cr.save()
                # Bubble center for scaling
                bcx = 10 + 100  # bx + bw/2
                bcy = 5 + 47    # by + bh/2
                cr.translate(bcx, bcy)
                cr.scale(self.bubble_scale, self.bubble_scale)
                cr.translate(-bcx, -bcy)
            if self.review_mode and not self.review_showing_meaning:
                bubble_data = {
                    "word": self.current_word["word"],
                    "phonetic": self.current_word["phonetic"],
                    "meaning": "???",
                }
                draw_bubble(cr, bubble_data, self.word_alpha)
            else:
                draw_bubble(cr, self.current_word, self.word_alpha)
            if self.bubble_scale > 0.01:
                cr.restore()

        # Draw corgi (blink if sleeping or petting)
        blink = self.is_blinking or self.pet_state in ("sleeping", "petting")
        draw_corgi(cr, self.corgi_surface, self.mask_surface, blink, self.bounce_offset)

        # Overlay layers
        self._draw_costume(cr)
        self._draw_running_effect(cr)
        self._draw_mood_mouth(cr)
        self._draw_sleep_overlay(cr)
        self._draw_petting_overlay(cr)
        self._draw_happy_overlay(cr)
        self._draw_belly_up_extra(cr)
        self._draw_particles(cr)
        self._draw_night_tint(cr)
        self._draw_stat_bars(cr)
        self._draw_pomodoro_timer(cr)
        self._draw_review_ui(cr)

        cr.restore()
        return True

    # --- Drawing: Overlay Methods ---

    def _draw_stat_bars(self, cr):
        bar_w = 60
        bar_h = 5
        base_x = CORGI_IMG_X + (CORGI_IMG_SIZE - bar_w) / 2
        base_y = CORGI_IMG_Y + CORGI_IMG_SIZE + 15

        # Mood icon + bar
        cr.set_source_rgba(0.4, 0.4, 0.4, 0.6)
        cr.select_font_face("Sans")
        cr.set_font_size(9)
        cr.move_to(base_x - 14, base_y + bar_h)
        cr.show_text("😊")

        cr.set_source_rgba(0.2, 0.2, 0.2, 0.3)
        cr.rectangle(base_x, base_y, bar_w, bar_h)
        cr.fill()
        mood_frac = self.mood / 100.0
        if mood_frac > 0.6:
            cr.set_source_rgba(0.3, 0.8, 0.3, 0.8)
        elif mood_frac > 0.3:
            cr.set_source_rgba(0.9, 0.8, 0.2, 0.8)
        else:
            cr.set_source_rgba(0.9, 0.3, 0.3, 0.8)
            # Flash warning when critically low
            if self.state_timer % 20 < 10:
                cr.set_source_rgba(1.0, 0.2, 0.2, 0.9)
        cr.rectangle(base_x, base_y, bar_w * mood_frac, bar_h)
        cr.fill()

        # Hunger icon + bar
        cr.set_source_rgba(0.4, 0.4, 0.4, 0.6)
        cr.set_font_size(9)
        cr.move_to(base_x - 14, base_y + bar_h + 3 + bar_h)
        cr.show_text("🍖")

        cr.set_source_rgba(0.2, 0.2, 0.2, 0.3)
        cr.rectangle(base_x, base_y + bar_h + 3, bar_w, bar_h)
        cr.fill()
        hunger_frac = self.hunger / 100.0
        if hunger_frac < 0.3 and self.state_timer % 20 < 10:
            cr.set_source_rgba(1.0, 0.4, 0.1, 0.9)
        else:
            cr.set_source_rgba(0.3, 0.5, 0.9, 0.8)
        cr.rectangle(base_x, base_y + bar_h + 3, bar_w * hunger_frac, bar_h)
        cr.fill()

        # Low mood sweat drop
        if self.mood < 25:
            sx = CORGI_IMG_X + CORGI_IMG_SIZE - 15
            sy = CORGI_IMG_Y + 25 + (self.state_timer % 30) * 0.5
            drop_alpha = 1.0 - (self.state_timer % 30) / 30.0
            cr.set_source_rgba(0.4, 0.7, 1.0, drop_alpha * 0.8)
            cr.move_to(sx, sy - 4)
            cr.line_to(sx - 3, sy + 2)
            cr.curve_to(sx - 3, sy + 5, sx + 3, sy + 5, sx + 3, sy + 2)
            cr.close_path()
            cr.fill()

    def _draw_sleep_overlay(self, cr):
        if self.pet_state != "sleeping":
            return
        # Zzz text animated
        phase = self.state_timer % 120
        zx = CORGI_IMG_X + CORGI_IMG_SIZE + 5
        zy = CORGI_IMG_Y - 10
        for i, ch in enumerate("Zzz"):
            offset = (phase + i * 40) % 120
            alpha = max(0.0, 1.0 - offset / 100.0)
            cr.set_source_rgba(0.4, 0.4, 0.7, alpha)
            cr.select_font_face("Sans")
            cr.set_font_size(14 + i * 4)
            cr.move_to(zx + i * 12, zy - offset * 0.3)
            cr.show_text(ch)
        # Breathing animation - subtle body scale
        breath = math.sin(self.state_timer * 0.08) * 2.5
        self.bounce_offset = int(breath)

    def _draw_running_effect(self, cr):
        if self.pet_state != "running":
            return
        cy = CORGI_IMG_Y + CORGI_IMG_SIZE // 2
        cx = CORGI_IMG_X
        phase = self.drag_anim_frame % 20
        for i in range(3):
            offset = (phase + i * 7) % 20
            alpha = max(0.0, 1.0 - offset / 20.0)
            cr.set_source_rgba(0.5, 0.5, 0.5, alpha * 0.5)
            cr.set_line_width(2)
            y = cy - 15 + i * 15
            cr.move_to(cx - 5 - offset, y)
            cr.line_to(cx - 15 - offset, y)
            cr.stroke()

    def _draw_petting_overlay(self, cr):
        if self.pet_state != "petting":
            return
        # Pink glow around corgi
        cx = CORGI_IMG_X + CORGI_IMG_SIZE // 2
        cy = CORGI_IMG_Y + CORGI_IMG_SIZE // 2
        glow_alpha = 0.1 + 0.05 * math.sin(self.state_timer * 0.15)
        pat = cairo.RadialGradient(cx, cy, CORGI_IMG_SIZE * 0.3, cx, cy, CORGI_IMG_SIZE * 0.7)
        pat.add_color_stop_rgba(0, 1.0, 0.6, 0.7, glow_alpha)
        pat.add_color_stop_rgba(1, 1.0, 0.6, 0.7, 0)
        cr.set_source(pat)
        cr.rectangle(CORGI_IMG_X - 20, CORGI_IMG_Y - 20, CORGI_IMG_SIZE + 40, CORGI_IMG_SIZE + 40)
        cr.fill()

    def _draw_belly_up_extra(self, cr):
        if self.pet_state != "belly_up" or self.flip_progress < 0.5:
            return
        # Heart shape above flipped corgi
        hx = CORGI_IMG_X + CORGI_IMG_SIZE // 2
        hy = CORGI_IMG_Y - 5
        cr.set_source_rgba(1.0, 0.4, 0.5, 0.9)
        cr.move_to(hx, hy + 6)
        cr.curve_to(hx, hy, hx - 8, hy, hx - 8, hy + 4)
        cr.curve_to(hx - 8, hy + 8, hx, hy + 12, hx, hy + 15)
        cr.curve_to(hx, hy + 12, hx + 8, hy + 8, hx + 8, hy + 4)
        cr.curve_to(hx + 8, hy, hx, hy, hx, hy + 6)
        cr.fill()

    def _draw_happy_overlay(self, cr):
        if self.pet_state != "happy":
            return
        # Rainbow glow around corgi
        cx = CORGI_IMG_X + CORGI_IMG_SIZE // 2
        cy = CORGI_IMG_Y + CORGI_IMG_SIZE // 2
        hue = (self.state_timer * 3) % 360
        import colorsys
        r, g, b = colorsys.hsv_to_rgb(hue / 360.0, 0.6, 1.0)
        glow_alpha = 0.12 + 0.05 * math.sin(self.state_timer * 0.1)
        pat = cairo.RadialGradient(cx, cy, CORGI_IMG_SIZE * 0.2, cx, cy, CORGI_IMG_SIZE * 0.6)
        pat.add_color_stop_rgba(0, r, g, b, glow_alpha)
        pat.add_color_stop_rgba(1, r, g, b, 0)
        cr.set_source(pat)
        cr.rectangle(CORGI_IMG_X - 20, CORGI_IMG_Y - 20, CORGI_IMG_SIZE + 40, CORGI_IMG_SIZE + 40)
        cr.fill()

    def _draw_costume(self, cr):
        if self.costume == "none":
            return
        y = CORGI_IMG_Y + self.bounce_offset

        if self.costume in ("hat", "full"):
            # Hat: gradient triangle + pom-pom
            hx = CORGI_IMG_X + CORGI_IMG_SIZE // 2
            hy = y + 10
            pat = cairo.LinearGradient(hx - 20, hy, hx + 20, hy)
            pat.add_color_stop_rgba(0, 0.8, 0.2, 0.2, 0.9)
            pat.add_color_stop_rgba(1, 0.9, 0.3, 0.1, 0.9)
            cr.set_source(pat)
            cr.move_to(hx, hy - 25)
            cr.line_to(hx - 22, hy + 5)
            cr.line_to(hx + 22, hy + 5)
            cr.close_path()
            cr.fill()
            # Pom-pom
            cr.set_source_rgba(1.0, 1.0, 1.0, 0.95)
            cr.arc(hx, hy - 25, 5, 0, 2 * math.pi)
            cr.fill()

        if self.costume in ("sunglasses", "full"):
            # Sunglasses: dark rects + bridge
            sy = y + EYE_CY
            cr.set_source_rgba(0.1, 0.1, 0.1, 0.9)
            for ex in (EYE_LX, EYE_RX):
                cr.rectangle(CORGI_IMG_X + ex - 12, sy - 6, 24, 12)
                cr.fill()
            # Bridge
            cr.set_source_rgba(0.1, 0.1, 0.1, 0.9)
            cr.set_line_width(2)
            cr.move_to(CORGI_IMG_X + EYE_LX + 12, sy)
            cr.line_to(CORGI_IMG_X + EYE_RX - 12, sy)
            cr.stroke()

        if self.costume in ("scarf", "full"):
            # Scarf: red band + stripes
            sx = CORGI_IMG_X + 10
            sy = y + CORGI_IMG_SIZE * 0.65
            cr.set_source_rgba(0.9, 0.15, 0.15, 0.9)
            cr.rectangle(sx, sy, CORGI_IMG_SIZE - 20, 8)
            cr.fill()
            # Stripes
            cr.set_source_rgba(1.0, 1.0, 1.0, 0.5)
            for i in range(3):
                cr.rectangle(sx + 10 + i * 40, sy + 1, 15, 6)
                cr.fill()

    def _draw_mood_mouth(self, cr):
        """Draw mood-based mouth expression on corgi face"""
        # Mouth position (below eyes, center of image)
        mx = CORGI_IMG_X + CORGI_IMG_SIZE // 2
        my = CORGI_IMG_Y + self.bounce_offset + int(CORGI_IMG_SIZE * 0.52)
        cr.set_line_width(2)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)

        if self.pet_state in ("sleeping", "belly_up", "petting"):
            return  # Don't draw mouth overlay in these states

        if self.mood > 70:
            # Happy smile
            cr.set_source_rgba(0.2, 0.15, 0.15, 0.7)
            cr.arc(mx, my - 4, 8, math.pi * 0.15, math.pi * 0.85)
            cr.stroke()
        elif self.mood > 40:
            # Neutral / slight expression
            cr.set_source_rgba(0.2, 0.15, 0.15, 0.5)
            cr.move_to(mx - 6, my)
            cr.line_to(mx + 6, my)
            cr.stroke()
        else:
            # Sad / frown
            cr.set_source_rgba(0.2, 0.15, 0.15, 0.7)
            cr.arc(mx, my + 8, 8, math.pi * 1.15, math.pi * 1.85)
            cr.stroke()

    def _draw_particles(self, cr):
        for p in self.particles:
            alpha = max(0.0, p["life"] / p["max_life"])
            if p["type"] == "sparkle":
                cr.set_source_rgba(p["r"], p["g"], p["b"], alpha)
                self._draw_star(cr, p["x"], p["y"], 4, 2)
            elif p["type"] == "heart":
                cr.set_source_rgba(p["r"], p["g"], p["b"], alpha)
                self._draw_mini_heart(cr, p["x"], p["y"], 5)

    def _draw_star(self, cr, cx, cy, outer, inner):
        points = []
        for i in range(10):
            angle = math.pi / 2 + i * math.pi / 5
            r = outer if i % 2 == 0 else inner
            points.append((cx + r * math.cos(angle), cy - r * math.sin(angle)))
        cr.move_to(*points[0])
        for pt in points[1:]:
            cr.line_to(*pt)
        cr.close_path()
        cr.fill()

    def _draw_mini_heart(self, cr, cx, cy, size):
        s = size
        cr.move_to(cx, cy + s * 0.3)
        cr.curve_to(cx, cy - s * 0.3, cx - s, cy - s * 0.3, cx - s, cy + s * 0.1)
        cr.curve_to(cx - s, cy + s * 0.6, cx, cy + s, cx, cy + s * 1.2)
        cr.curve_to(cx, cy + s, cx + s, cy + s * 0.6, cx + s, cy + s * 0.1)
        cr.curve_to(cx + s, cy - s * 0.3, cx, cy - s * 0.3, cx, cy + s * 0.3)
        cr.fill()

    def _draw_night_tint(self, cr):
        if not self.is_nighttime:
            return
        cr.set_source_rgba(0.1, 0.05, 0.2, 0.25)
        cr.rectangle(0, 0, PET_W, PET_H)
        cr.fill()

    def _draw_pomodoro_timer(self, cr):
        if not self.pomodoro_active:
            return
        # Circle with arc progress
        cx = CORGI_IMG_X + CORGI_IMG_SIZE // 2
        cy = CORGI_IMG_Y + CORGI_IMG_SIZE // 2
        radius = 20

        duration = (self.pomodoro_focus_duration if self.pomodoro_phase == "focus"
                     else self.pomodoro_break_duration)
        elapsed = time.time() - self.pomodoro_start_time
        remaining = max(0, duration - elapsed)
        frac = remaining / duration if duration > 0 else 0

        # Background circle
        cr.set_source_rgba(0.2, 0.2, 0.2, 0.4)
        cr.arc(cx, cy, radius, 0, 2 * math.pi)
        cr.fill()

        # Progress arc
        if self.pomodoro_phase == "focus":
            cr.set_source_rgba(0.9, 0.3, 0.3, 0.8)
        else:
            cr.set_source_rgba(0.3, 0.8, 0.3, 0.8)
        cr.set_line_width(4)
        cr.arc(cx, cy, radius, -math.pi / 2, -math.pi / 2 + 2 * math.pi * frac)
        cr.stroke()

        # MM:SS text
        mins = int(remaining) // 60
        secs = int(remaining) % 60
        text = f"{mins:02d}:{secs:02d}"
        cr.set_source_rgba(1.0, 1.0, 1.0, 0.9)
        cr.select_font_face("Sans")
        cr.set_font_size(11)
        extents = cr.text_extents(text)
        cr.move_to(cx - extents.width / 2, cy + extents.height / 2)
        cr.show_text(text)

    def _draw_review_ui(self, cr):
        if not self.review_mode:
            return
        total = len(self.review_queue)
        if total == 0:
            return
        # Progress text
        progress_text = f"📖 {self.review_index + 1}/{total}"
        cr.set_source_rgba(0.2, 0.3, 0.5, 0.9)
        cr.select_font_face("Sans")
        cr.set_font_size(10)
        cr.move_to(15, 115)
        cr.show_text(progress_text)
        # Hint text
        if not self.review_showing_meaning:
            hint = "点击看释义 | 右键: ✓ ✗"
        else:
            hint = "右键: ✓记住了 ✗没记住"
        cr.set_source_rgba(0.5, 0.5, 0.5, 0.7)
        cr.set_font_size(9)
        cr.move_to(15, 128)
        cr.show_text(hint)

    # --- Particles ---

    def _spawn_sparkle_particles(self):
        cx = CORGI_IMG_X + CORGI_IMG_SIZE // 2
        cy = CORGI_IMG_Y + CORGI_IMG_SIZE // 2
        colors = [
            (1.0, 0.85, 0.3),   # gold
            (1.0, 1.0, 1.0),    # white
            (0.5, 0.7, 1.0),    # blue
        ]
        for _ in range(random.randint(15, 20)):
            color = random.choice(colors)
            self.particles.append({
                "type": "sparkle",
                "x": cx + random.randint(-40, 40),
                "y": cy + random.randint(-40, 40),
                "vx": random.uniform(-2, 2),
                "vy": random.uniform(-3, -0.5),
                "life": random.randint(20, 40),
                "max_life": 40,
                "r": color[0], "g": color[1], "b": color[2],
            })

    def _spawn_heart_particle(self, x, y):
        r, g, b = random.choice([
            (1.0, 0.5, 0.6),
            (1.0, 0.3, 0.4),
        ])
        self.particles.append({
            "type": "heart",
            "x": x, "y": y,
            "vx": random.uniform(-0.5, 0.5),
            "vy": random.uniform(-2, -1),
            "life": random.randint(20, 35),
            "max_life": 35,
            "r": r, "g": g, "b": b,
        })

    def _update_particles(self):
        alive = []
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["vy"] += 0.03  # gravity
            p["life"] -= 1
            if p["life"] > 0:
                alive.append(p)
        self.particles = alive

    # --- Pomodoro ---

    def _start_pomodoro(self, widget=None):
        self.pomodoro_active = True
        self.pomodoro_phase = "focus"
        self.pomodoro_start_time = time.time()
        self._transition_to("normal")

    def _stop_pomodoro(self, widget=None):
        self.pomodoro_active = False
        self.pomodoro_phase = None

    def _update_pomodoro(self):
        if not self.pomodoro_active:
            return
        duration = (self.pomodoro_focus_duration if self.pomodoro_phase == "focus"
                     else self.pomodoro_break_duration)
        elapsed = time.time() - self.pomodoro_start_time
        if elapsed >= duration:
            if self.pomodoro_phase == "focus":
                self.pomodoro_sessions += 1
                self.pomodoro_phase = "break"
                self.pomodoro_start_time = time.time()
                self._transition_to("happy")
                self.happy_timer = 60
                self._play_bark()
                self._spawn_sparkle_particles()
                # Show notification bubble
                self.current_word = {
                    "word": "🍅 专注完成!",
                    "phonetic": f"第 {self.pomodoro_sessions} 个番茄",
                    "meaning": "休息5分钟吧~",
                }
                self.showing_word = True
                self.word_alpha = 1.0
                self.word_fading = False
                self.bubble_scale = 0.0
                self.bubble_appearing = True
                GLib.timeout_add(5000, self._start_fade)
                self._save_state()
            else:
                self.pomodoro_phase = "focus"
                self.pomodoro_start_time = time.time()
                self._play_bark()
                self.current_word = {
                    "word": "🍅 休息结束!",
                    "phonetic": f"开始第 {self.pomodoro_sessions + 1} 个番茄",
                    "meaning": "继续加油~",
                }
                self.showing_word = True
                self.word_alpha = 1.0
                self.word_fading = False
                self.bubble_scale = 0.0
                self.bubble_appearing = True
                self._bounce_up()
                GLib.timeout_add(5000, self._start_fade)

    # --- Review ---

    def _init_word_mastery(self):
        for w in self.words:
            word = w["word"]
            if word not in self.word_mastery:
                self.word_mastery[word] = {
                    "ease": 2.5,
                    "interval": 1,
                    "next_review": 0,
                }

    def _start_review(self, widget=None):
        now = time.time()
        self.review_queue = [
            w for w in self.words
            if self.word_mastery.get(w["word"], {}).get("next_review", 0) <= now
        ]
        if not self.review_queue:
            return
        random.shuffle(self.review_queue)
        self.review_queue = self.review_queue[:20]
        self.review_index = 0
        self.review_mode = True
        self.review_showing_meaning = False
        # Track original ease for summary
        self._original_ease = {w["word"]: self.word_mastery.get(w["word"], {}).get("ease", 2.5)
                               for w in self.review_queue}
        self.current_word = self.review_queue[0]
        self.showing_word = True
        self.word_alpha = 1.0
        self.word_fading = False
        self.bubble_scale = 0.0
        self.bubble_appearing = True
        self._play_bark()
        self.window.queue_draw()

    def _answer_review(self, correct):
        if not self.review_mode or self.review_index >= len(self.review_queue):
            return
        word = self.review_queue[self.review_index]["word"]
        m = self.word_mastery.get(word, {"ease": 2.5, "interval": 1, "next_review": 0})
        if correct:
            m["ease"] = max(1.3, m.get("ease", 2.5)) + 0.15
            m["interval"] = max(1, m.get("interval", 1)) * m["ease"]
            self._spawn_sparkle_particles()
            self._bounce_up()
        else:
            m["ease"] = max(1.3, m.get("ease", 2.5) - 0.2)
            m["interval"] = 1
        m["next_review"] = time.time() + m["interval"] * 86400
        self.word_mastery[word] = m

        self.review_index += 1
        if self.review_index >= len(self.review_queue):
            self._end_review()
        else:
            self.review_showing_meaning = False
            self.current_word = self.review_queue[self.review_index]
            self.word_alpha = 1.0
            self.showing_word = True
            self.bubble_scale = 0.0
            self.bubble_appearing = True
            self.window.queue_draw()
        self._save_state()

    def _toggle_review_meaning(self):
        if self.review_mode and self.current_word:
            self.review_showing_meaning = not self.review_showing_meaning
            self.word_alpha = 1.0
            self.window.queue_draw()

    def _end_review(self):
        total = len(self.review_queue)
        correct_count = sum(1 for i, w in enumerate(self.review_queue[:self.review_index])
                          if self.word_mastery.get(w["word"], {}).get("ease", 2.5) >
                          self._original_ease.get(w["word"], 2.5))
        # Show summary bubble
        if total > 0 and self.review_index > 0:
            pct = int(correct_count / self.review_index * 100) if self.review_index > 0 else 0
            self.current_word = {
                "word": f"复习完成!",
                "phonetic": f"{self.review_index}/{total} 词",
                "meaning": f"正确率 {pct}%",
            }
            self.showing_word = True
            self.word_alpha = 1.0
            self.word_fading = False
            self.bubble_scale = 0.0
            self.bubble_appearing = True
            self._spawn_sparkle_particles()
            self._bounce_up()
            GLib.timeout_add(4000, self._start_fade)

        self.review_mode = False
        self.review_showing_meaning = False
        self.review_queue = []
        self.review_index = 0
        self.window.queue_draw()

    # --- Screenshot ---

    def _take_screenshot(self, widget=None):
        w = int(PET_W * self.scale)
        h = int(PET_H * self.scale)
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        cr = cairo.Context(surface)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        cr.save()
        cr.scale(self.scale, self.scale)
        blink = self.is_blinking or self.pet_state in ("sleeping", "petting")
        if self.showing_word and self.current_word and self.word_alpha > 0:
            draw_bubble(cr, self.current_word, self.word_alpha)
        draw_corgi(cr, self.corgi_surface, self.mask_surface, blink, self.bounce_offset)
        self._draw_costume(cr)
        cr.restore()

        timestamp = int(time.time())
        if sys.platform == "win32":
            save_dir = os.path.join(os.path.expanduser("~"), "Desktop")
            os.makedirs(save_dir, exist_ok=True)
            filename = os.path.join(save_dir, f"corgi_screenshot_{timestamp}.png")
        else:
            filename = os.path.expanduser(f"~/corgi_screenshot_{timestamp}.png")
        surface.write_to_png(filename)

    # --- Day/Night ---

    def _check_day_night(self):
        hour = datetime.now().hour
        self.is_nighttime = hour >= 20 or hour < 7

    # --- Window ---

    def _create_window(self):
        self.window = Gtk.Window()
        self.window.set_title("Corgi Pet")
        self.window.set_decorated(False)
        self.window.set_app_paintable(True)
        self.window.set_keep_above(True)
        self.window.set_skip_taskbar_hint(True)
        self.window.set_skip_pager_hint(True)
        self.window.set_default_size(PET_W, PET_H)
        self.window.move(self.pos_x, self.pos_y)

        screen = self.window.get_screen()
        visual = screen.get_rgba_visual()
        if visual and screen.is_composited():
            self.window.set_visual(visual)

        self.window.connect("destroy", self._on_destroy)
        self.window.connect("draw", self._on_draw)
        self.window.connect("button-press-event", self._on_press)
        self.window.connect("button-release-event", self._on_release)
        self.window.connect("motion-notify-event", self._on_motion)
        self.window.connect("scroll-event", self._on_scroll)

        self.window.set_events(
            self.window.get_events()
            | Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.BUTTON_MOTION_MASK
            | Gdk.EventMask.SCROLL_MASK
        )

        self._create_menu()
        self.window.show_all()

    # --- Menu ---

    def _create_menu(self):
        self.menu = Gtk.Menu()

        if self.review_mode:
            # Review mode menu
            item_show = Gtk.MenuItem(label="显示释义" if not self.review_showing_meaning else "隐藏释义")
            item_show.connect("activate", lambda w: self._toggle_review_meaning())
            self.menu.append(item_show)

            item_correct = Gtk.MenuItem(label="✓ 记住了")
            item_correct.connect("activate", lambda w: self._answer_review(True))
            self.menu.append(item_correct)

            item_wrong = Gtk.MenuItem(label="✗ 没记住")
            item_wrong.connect("activate", lambda w: self._answer_review(False))
            self.menu.append(item_wrong)

            sep_r = Gtk.SeparatorMenuItem()
            self.menu.append(sep_r)

            item_end_review = Gtk.MenuItem(label="结束复习")
            item_end_review.connect("activate", lambda w: self._end_review())
            self.menu.append(item_end_review)
        else:
            # Normal menu
            item_word = Gtk.MenuItem(label="下一个单词")
            item_word.connect("activate", lambda w: self._trigger_word())
            self.menu.append(item_word)

            item_review = Gtk.MenuItem(label="复习单词")
            item_review.connect("activate", lambda w: self._start_review())
            self.menu.append(item_review)

            sep1 = Gtk.SeparatorMenuItem()
            self.menu.append(sep1)

            item_feed = Gtk.MenuItem(label="喂食")
            item_feed.connect("activate", lambda w: self._feed_pet())
            self.menu.append(item_feed)

            # Costume submenu
            costume_menu = Gtk.Menu()
            costume_item = Gtk.MenuItem(label="换装")
            costume_item.set_submenu(costume_menu)
            costume_labels = {"none": "无", "hat": "帽子", "sunglasses": "墨镜", "scarf": "围巾", "full": "全套"}
            for c in COSTUME_OPTIONS:
                label = costume_labels.get(c, c)
                if c == self.costume:
                    label = "● " + label
                sub = Gtk.MenuItem(label=label)
                sub.connect("activate", lambda w, cost=c: self._set_costume(cost))
                costume_menu.append(sub)
            self.menu.append(costume_item)

            # Pomodoro toggle
            if self.pomodoro_active:
                item_pomo = Gtk.MenuItem(label="停止番茄钟")
                item_pomo.connect("activate", lambda w: self._stop_pomodoro())
            else:
                item_pomo = Gtk.MenuItem(label="番茄钟")
                item_pomo.connect("activate", lambda w: self._start_pomodoro())
            self.menu.append(item_pomo)

            item_screenshot = Gtk.MenuItem(label="截图")
            item_screenshot.connect("activate", lambda w: self._take_screenshot())
            self.menu.append(item_screenshot)

        sep2 = Gtk.SeparatorMenuItem()
        self.menu.append(sep2)

        item_about = Gtk.MenuItem(label="关于")
        item_about.connect("activate", self._show_about)
        self.menu.append(item_about)

        item_quit = Gtk.MenuItem(label="退出")
        item_quit.connect("activate", lambda w: Gtk.main_quit())
        self.menu.append(item_quit)

        self.menu.show_all()

    def _set_costume(self, cost):
        self.costume = cost
        self._save_state()
        self._create_menu()
        self._bounce_up()
        self._spawn_sparkle_particles()
        self.window.queue_draw()

    # --- Animate ---

    def _animate(self):
        self.state_timer += 1
        self._update_stats()
        self._check_idle()

        # Bubble pop-in animation (0→1.1→1.0)
        if self.bubble_appearing:
            if self.bubble_scale < 1.1:
                self.bubble_scale += 0.15
            elif self.bubble_scale > 1.0:
                self.bubble_scale -= 0.03
                if self.bubble_scale <= 1.0:
                    self.bubble_scale = 1.0
                    self.bubble_appearing = False

        # Flip animation progress
        if self.flip_progress != self.flip_target:
            diff = self.flip_target - self.flip_progress
            self.flip_progress += diff * 0.15
            if abs(self.flip_progress - self.flip_target) < 0.01:
                self.flip_progress = self.flip_target

        # Check day/night every ~60 seconds (1200 ticks at 50ms)
        if self.state_timer % 1200 == 0:
            self._check_day_night()

        self._update_state_machine()
        self._update_particles()
        self._update_pomodoro()
        self.window.queue_draw()

        # Adaptive frame rate: slow down when idle
        has_animation = (
            self.particles or
            self.bubble_appearing or
            self.showing_word or
            self.pet_state in ("running", "happy", "belly_up", "petting") or
            self.flip_progress != self.flip_target or
            self.pomodoro_active
        )
        target_interval = 50 if has_animation else 200
        if target_interval != self._anim_interval:
            self._anim_interval = target_interval
            if self._anim_timer_id is not None:
                GLib.source_remove(self._anim_timer_id)
            self._anim_timer_id = GLib.timeout_add(self._anim_interval, self._animate)
            return False  # Cancel current timer, new one starts

        return True

    # --- Blink ---

    def _blink_cycle(self):
        self.is_blinking = True
        self.window.queue_draw()
        GLib.timeout_add(150, self._unblink)
        GLib.timeout_add(random.randint(2000, 5000), self._blink_cycle)
        return False

    def _unblink(self):
        self.is_blinking = False
        self.window.queue_draw()
        return False

    # --- About ---

    def _show_about(self, widget=None):
        dlg = Gtk.MessageDialog(
            parent=self.window,
            modal=True,
            destroy_with_parent=True,
            message_type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK,
            text="柯基桌面宠物 v3.1 (打磨版)\n\n"
                 "左键拖动移动，学习单词！\n"
                 "双击柯基翻肚皮！\n"
                 "长按头部摸摸它！\n"
                 "滚轮或右键拖拽缩放。\n"
                 "右键打开菜单。",
        )
        dlg.run()
        dlg.destroy()

    def _on_destroy(self, widget=None):
        self._save_state()
        Gtk.main_quit()

    def run(self):
        Gtk.main()


if __name__ == "__main__":
    pet = CorgiPet()
    pet.run()
