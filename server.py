#!/usr/bin/env python3
"""周易占卜服务器 - 本地解卦引擎（基于梅花易数正统断卦规则）"""
import json, http.server, socketserver, os, sys

PORT = int(os.environ.get('PORT', 8080))
HTML_DIR = os.path.dirname(os.path.abspath(__file__))

# ===== 八卦基础信息 =====
BAGUA_INFO = {
    '乾': {'nature': '天', 'wuxing': '金', 'direction': '西北', 'family': '父', 'body': '首', 'animal': '马'},
    '兑': {'nature': '泽', 'wuxing': '金', 'direction': '西', 'family': '少女', 'body': '口', 'animal': '羊'},
    '离': {'nature': '火', 'wuxing': '火', 'direction': '南', 'family': '中女', 'body': '目', 'animal': ''},
    '震': {'nature': '雷', 'wuxing': '木', 'direction': '东', 'family': '长男', 'body': '足', 'animal': '龙'},
    '巽': {'nature': '风', 'wuxing': '木', 'direction': '东南', 'family': '长女', 'body': '股', 'animal': '鸡'},
    '坎': {'nature': '水', 'wuxing': '水', 'direction': '北', 'family': '中男', 'body': '耳', 'animal': '豕'},
    '艮': {'nature': '山', 'wuxing': '土', 'direction': '东北', 'family': '少男', 'body': '手', 'animal': '狗'},
    '坤': {'nature': '地', 'wuxing': '土', 'direction': '西南', 'family': '母', 'body': '腹', 'animal': '牛'}
}

# ===== 八卦生体征兆 =====
BAGUA_SHENG_TI = {
    '乾': '乾卦生体，主有功名之喜，或得长辈贵人之助。乾为天、为君、为父，代表权威与领导力。利西北方，秋冬季节更佳。',
    '兑': '兑卦生体，主有喜悦之事，或得口舌之利。兑为泽、为悦、为少女，代表沟通与愉悦。利西方，秋季更佳。',
    '离': '离卦生体，主有文书之喜，或得南方之财。离为火、为明、为中女，代表文明与智慧。利南方，夏季更佳。',
    '震': '震卦生体，主有升进之喜，或得山林草木之利。震为雷、为动、为长男，代表行动与突破。利东方，春季更佳。',
    '巽': '巽卦生体，主有利市之财，得东南方之益，或文书之喜。巽为风、为入、为长女，代表渗透与传播。利东南方，春夏更佳。',
    '坎': '坎卦生体，主有水域之利，或得北方之人相助。坎为水、为险、为中男，代表智慧与流动。利北方，冬季更佳。',
    '艮': '艮卦生体，主有田产之安，得东北方之利。艮为山、为止、为少男，代表稳定与守护。利东北方，冬春之交更佳。',
    '坤': '坤卦生体，主有田产之益，得乡邻之助。坤为地、为顺、为母，代表包容与承载。利西南方，夏秋之交更佳。'
}

# ===== 八卦克体征兆 =====
BAGUA_KE_TI = {
    '乾': '乾卦克体，主有官非之忧，或受长辈责难。乾为刚健，克体则主强势压制。西北方不宜进，秋冬需谨慎。',
    '兑': '兑卦克体，主有口舌之争，或饮食之患。兑为口舌，克体则主言语冲突。西方不利，秋季需谨慎。',
    '离': '离卦克体，主有文书之失，或南方火灾之忧。离为火，克体则主急躁冲动。南方不利，夏季需谨慎。',
    '震': '震卦克体，主有虚惊之扰，或山林之损失。震为动，克体则主突发变故。东方不利，春季需谨慎。',
    '巽': '巽卦克体，主有山林之损，东南方不利，或文书之失。巽为风，克体则主漂泊不定。东南方不利，春夏需谨慎。',
    '坎': '坎卦克体，主有水险之忧，盗贼之患，或酒后之灾。坎为险，克体则主陷入困境。北方不利，冬季需谨慎。',
    '艮': '艮卦克体，主有谋事之阻，或坟墓之忧。艮为止，克体则主停滞不前。东北方不利，冬春之交需谨慎。',
    '坤': '坤卦克体，主有田产之争，小人暗算。坤为顺，克体则主被动受制。西南方不宜动，夏秋之交需谨慎。'
}

# ===== 五行生克关系 =====
WX_SHENG = {'金': '水', '水': '木', '木': '火', '火': '土', '土': '金'}
WX_KE = {'金': '木', '木': '土', '土': '水', '水': '火', '火': '金'}
WX_BEI_SHENG = {'金': '土', '水': '金', '木': '水', '火': '木', '土': '火'}
WX_BEI_KE = {'金': '火', '木': '金', '水': '土', '火': '水', '土': '木'}

# ===== 月份五行旺衰 =====
def get_season_wuxing(month):
    """根据农历月份判断当令五行"""
    if month in [1, 2]: return '木'
    elif month in [4, 5]: return '火'
    elif month in [7, 8]: return '金'
    elif month in [10, 11]: return '水'
    elif month in [3, 6, 9, 12]: return '土'
    return '土'

def is_wang(wuxing, month):
    """判断五行在当月的旺衰状态"""
    season_wx = get_season_wuxing(month)
    if wuxing == season_wx: return '旺', '当令得时，力量最强'
    if WX_BEI_SHENG.get(wuxing) == season_wx: return '相', '被当令所生，力量次强'
    if WX_SHENG.get(wuxing) == season_wx: return '休', '生当令者，力量衰退'
    if WX_KE.get(wuxing) == season_wx: return '囚', '克当令者，力量被困'
    return '死', '被当令所克，力量最弱'

def wx_relation(ti_wx, yong_wx):
    """判断体用关系"""
    if ti_wx == yong_wx: return '比和'
    if WX_SHENG.get(ti_wx) == yong_wx: return '体生用'
    if WX_KE.get(ti_wx) == yong_wx: return '体克用'
    if WX_BEI_SHENG.get(ti_wx) == yong_wx: return '用生体'
    if WX_BEI_KE.get(ti_wx) == yong_wx: return '用克体'
    return '比和'

# ===== 体用关系详细解释 =====
TIYONG_EXPLANATIONS = {
    '用生体': {
        'judgment': '大吉',
        'description': '用生体，有进益之喜。外部环境生助自身，如得天时地利，所求之事有外力相助，进益可期。',
        'advice': '宜主动出击，把握时机。可借助贵人之力，向用卦所代表的方位或方向寻求突破。但需注意适可而止，不可因吉而贪进。',
        'timing': '用卦当令或生体之时，即为事成之期。'
    },
    '比和': {
        'judgment': '吉',
        'description': '体用比和，则百事顺遂。体用五行相同，主事情和谐平稳，无大阻碍，顺其自然可成。',
        'advice': '保持平常心，不必焦虑。顺其自然，维持现状即可。不宜有大变动，稳中求进为上策。',
        'timing': '体卦五行当令之时，事可成。'
    },
    '体克用': {
        'judgment': '中吉',
        'description': '体克用，诸事吉。自身能掌控局面，所求可得，但克制需费气力，过程不会轻松。',
        'advice': '宜积极主动，但要注意方式方法。以柔克刚、以德服人方为正道。不可过于强势，否则虽胜犹败。',
        'timing': '体卦旺相之时，克用有力，事可成。'
    },
    '体生用': {
        'judgment': '不吉',
        'description': '体生用，有耗失之患。自身能量外泄，主付出多而收获少，有耗财耗神之虞。不宜强求，宜守不宜进。',
        'advice': '宜守不宜进，量力而行。如必须行动，应控制投入，设定止损线。先稳固自身根基，待体卦旺相之时再图发展。',
        'timing': '体卦转旺、用卦受制之时，方可行动。'
    },
    '用克体': {
        'judgment': '凶',
        'description': '用克体，诸事凶。外部力量克制自身，主受制于人，阻力重重，不宜妄动。',
        'advice': '暂且搁置，韬光养晦。切忌冲动行事，否则恐有更大损失。宜静待时机转变，待用卦受制、体卦得助之时，方可重新谋划。',
        'timing': '用卦失令、体卦转旺之时，方可再议。'
    }
}

# ===== 梅花易数解卦引擎 =====
def interpret_meihua(data):
    question = data.get('question', '')
    hex_name = data.get('hexName', '')
    hex_guaci = data.get('hexGuaCi', '')
    hex_xiang = data.get('hexXiang', '')
    mutual_name = data.get('mutualName', '')
    mutual_guaci = data.get('mutualGuaCi', '')
    mutual_xiang = data.get('mutualXiang', '')
    changed_name = data.get('changedName', '')
    changed_guaci = data.get('changedGuaCi', '')
    changed_xiang = data.get('changedXiang', '')
    moving = data.get('moving', 0)
    ti_name = data.get('tiGangName', '')
    ti_wx = data.get('tiGangWuxing', '')
    yong_name = data.get('yongGangName', '')
    yong_wx = data.get('yongGangWuxing', '')
    upper_name = data.get('upperName', '')
    lower_name = data.get('lowerName', '')
    lunar_month = data.get('lunarMonth', 6)
    lunar_info = data.get('lunarInfo', '')

    if not isinstance(lunar_month, int) or lunar_month < 1 or lunar_month > 12:
        lunar_month = 6

    rel = wx_relation(ti_wx, yong_wx)
    rel_info = TIYONG_EXPLANATIONS.get(rel, TIYONG_EXPLANATIONS['比和'])

    ti_status, ti_desc = is_wang(ti_wx, lunar_month)
    yong_status, yong_desc = is_wang(yong_wx, lunar_month)

    result = []

    result.append('【卦象总览】')
    result.append(f'本卦：{hex_name}（上{upper_name}下{lower_name}）')
    result.append(f'卦辞：「{hex_guaci}」')
    result.append(f'象曰：{hex_xiang}')
    result.append(f'动爻：第{moving}爻')
    if mutual_name:
        result.append(f'互卦：{mutual_name}')
    if changed_name:
        result.append(f'变卦：{changed_name}')
    result.append('')

    result.append('【体用分析】')
    result.append(f'体卦：{ti_name}（{BAGUA_INFO[ti_name]["nature"]}）属{ti_wx}，代表求卦者自身')
    result.append(f'用卦：{yong_name}（{BAGUA_INFO[yong_name]["nature"]}）属{yong_wx}，代表所占之事')
    result.append('')
    result.append(f'体用关系：{rel}')
    result.append(f'吉凶判断：{rel_info["judgment"]}')
    result.append('')
    result.append(rel_info['description'])
    result.append('')

    if rel == '用生体' and yong_name in BAGUA_SHENG_TI:
        result.append(f'征兆：{BAGUA_SHENG_TI[yong_name]}')
        result.append('')
    elif rel == '用克体' and yong_name in BAGUA_KE_TI:
        result.append(f'征兆：{BAGUA_KE_TI[yong_name]}')
        result.append('')

    result.append('【五行旺衰】')
    result.append(f'当前农历月份：{lunar_month}月')
    result.append(f'当令五行：{get_season_wuxing(lunar_month)}')
    result.append('')
    result.append(f'体卦{ti_name}（{ti_wx}）：{ti_status} - {ti_desc}')
    result.append(f'用卦{yong_name}（{yong_wx}）：{yong_status} - {yong_desc}')
    result.append('')

    if ti_status in ['旺', '相']:
        result.append('体卦得令旺相，主自身气运强盛，能抗外扰，有利于所占之事。')
    else:
        result.append('体卦失令衰弱，主自身气运不足，宜韬光养晦，不宜冒进。')

    if yong_status in ['旺', '相']:
        result.append('用卦得令旺相，主所问之事能量充足，但需注意是否对体卦造成压力。')
    else:
        result.append('用卦失令衰弱，主所问之事能量不足，难以成事。')
    result.append('')

    if mutual_name:
        result.append('【互卦分析】')
        result.append(f'互卦：{mutual_name}')
        result.append(f'卦辞：「{mutual_guaci}」')
        result.append(f'象曰：{mutual_xiang}')
        result.append('')
        result.append('互卦代表事情发展的中间过程，揭示事物内在的隐藏结构与演变趋势。')

        mutual_upper_wx = data.get('mutualUpperWuxing', '')
        mutual_lower_wx = data.get('mutualLowerWuxing', '')

        if mutual_upper_wx:
            r = wx_relation(ti_wx, mutual_upper_wx)
            if r == '用生体':
                result.append(f'互卦上卦五行（{mutual_upper_wx}）生助体卦（{ti_wx}），说明事情发展过程中有暗中相助的因素。')
            elif r == '用克体':
                result.append(f'互卦上卦五行（{mutual_upper_wx}）克制体卦（{ti_wx}），说明事情发展过程中有暗中阻碍。')
            elif r == '体生用':
                result.append(f'体卦（{ti_wx}）生互卦上卦（{mutual_upper_wx}），说明过程中需要付出额外努力。')
            elif r == '体克用':
                result.append(f'体卦（{ti_wx}）克互卦上卦（{mutual_upper_wx}），说明过程中能够掌控局面。')
            else:
                result.append(f'互卦与体卦五行比和，过程中无大波澜。')
        result.append('')

    if changed_name:
        result.append('【变卦分析】')
        result.append(f'变卦：{changed_name}')
        result.append(f'卦辞：「{changed_guaci}」')
        result.append(f'象曰：{changed_xiang}')
        result.append('')
        result.append('变卦代表事情的最终结局和发展方向。')

        changed_upper_wx = data.get('changedUpperWuxing', '')
        changed_lower_wx = data.get('changedLowerWuxing', '')

        if changed_upper_wx:
            r = wx_relation(ti_wx, changed_upper_wx)
            if r == '用生体':
                result.append(f'变卦上卦五行（{changed_upper_wx}）生助体卦（{ti_wx}），最终结局对求卦者有利，先难后成之象。')
            elif r == '用克体':
                result.append(f'变卦上卦五行（{changed_upper_wx}）克制体卦（{ti_wx}），最终结局不利，宜早做打算，防患于未然。')
            elif r == '体生用':
                result.append(f'体卦（{ti_wx}）生变卦上卦（{changed_upper_wx}），最终需要付出较多，但能够完成。')
            elif r == '体克用':
                result.append(f'体卦（{ti_wx}）克变卦上卦（{changed_upper_wx}），最终能够掌控局面，但需努力。')
            else:
                result.append(f'变卦与体卦五行比和，最终结局平稳。')
        result.append('')

    result.append('【动爻分析】')
    result.append(f'第{moving}爻发动')

    if moving <= 3:
        result.append('动在内卦（下卦）。内卦主近、主内、主自身。')
        result.append('事情变化源于自身或内部因素，宜反求诸己，从自身找原因和突破口。')
        result.append('动爻距体卦近，变化来得较快。')
    else:
        result.append('动在外卦（上卦）。外卦主远、主外、主他人。')
        result.append('事情变化源于外部环境或他人影响，宜关注外界信号，顺势而为。')
        result.append('动爻距用卦近，变化来自外部。')
    result.append('')

    result.append('【综合建议】')
    result.append(f'吉凶等级：{rel_info["judgment"]}')
    result.append('')
    result.append(rel_info['advice'])
    result.append('')
    result.append(f'应期提示：{rel_info["timing"]}')
    result.append('')

    ti_direction = BAGUA_INFO[ti_name]['direction']
    yong_direction = BAGUA_INFO[yong_name]['direction']

    if moving <= 3:
        result.append(f'方位提示：动爻在内，变化源于自身。宜从自身条件出发，先修内功。方位上利{ti_direction}方（体卦方位）。')
    else:
        result.append(f'方位提示：动在外，需关注外部环境变化。方位上留意{yong_direction}方（用卦方位），可能有贵人或机遇。')

    return '\n'.join(result)


# ===== 六解卦引擎 =====
def interpret_liuyao(data):
    question = data.get('question', '')
    hex_name = data.get('hexName', '')
    hex_guaci = data.get('hexGuaCi', '')
    hex_xiang = data.get('hexXiang', '')
    mutual_name = data.get('mutualName', '')
    mutual_guaci = data.get('mutualGuaCi', '')
    mutual_xiang = data.get('mutualXiang', '')
    changed_name = data.get('changedName', '')
    changed_guaci = data.get('changedGuaCi', '')
    changed_xiang = data.get('changedXiang', '')
    moving_lines = data.get('movingLines', [])
    moving_yao_texts = data.get('movingYaoTexts', [])
    lines_desc = data.get('linesDesc', '')
    count = len(moving_lines)

    yao_names = ['初', '二', '三', '四', '五', '上']

    def yao_label(pos, is_yang):
        nature = '九' if is_yang else '六'
        if pos == 1: return '初' + nature
        if pos == 6: return '上' + nature
        return nature + yao_names[pos - 1]

    result = []

    result.append('【卦象总览】')
    result.append(f'本卦：{hex_name}')
    result.append(f'卦辞：「{hex_guaci}」')
    result.append(f'象曰：{hex_xiang}')
    result.append(f'六爻排盘：{lines_desc}')
    result.append(f'动爻数量：{count}个')
    if changed_name:
        result.append(f'变卦：{changed_name}')
    if mutual_name:
        result.append(f'互卦：{mutual_name}')
    result.append('')

    result.append('【动爻断法】')

    if count == 0:
        result.append('此卦六爻皆静，无动爻。以本卦卦辞断之。')
        result.append('')
        result.append(f'卦辞「{hex_guaci}」即为此事之核心指引。')
        result.append('卦象平稳，事情发展较为确定，没有大的变数。')
    elif count == 1:
        m = moving_lines[0]
        yt = moving_yao_texts[0] if moving_yao_texts else ''
        lines = data.get('lines', [1]*6)
        result.append('一发动，以该动爻爻辞断之。')
        result.append('')
        result.append(f'第{m}爻（{yao_label(m, lines[m-1])}）动')
        result.append(f'爻辞：「{yt}」')
        result.append('')
        result.append('此爻为此次占卜之核心指引，需仔细体悟其中深意。')
        if m <= 3:
            result.append('动爻在内卦（下卦），变化源于自身。内卦主近、主内，宜反求诸己。')
        else:
            result.append('动爻在外卦（上卦），变化来自外部。外卦主远、主外，宜关注外界信号。')
    elif count == 2:
        result.append('二爻发动，以二动爻爻辞断之。')
        lines = data.get('lines', [])
        yin_count = sum(1 for m in moving_lines if lines[m-1] == 0)
        yang_count = sum(1 for m in moving_lines if lines[m-1] == 1)
        if yin_count == 1 and yang_count == 1:
            result.append('一阴一阳发动，以阴爻爻辞为主，阳爻辞为辅。')
        else:
            result.append('二爻同阴或同阳，取上位动爻爻辞为主。')
        result.append('')
        for m, yt in zip(moving_lines, moving_yao_texts):
            result.append(f'第{m}爻（{yao_label(m, lines[m-1])}）：「{yt}」')
    elif count == 3:
        result.append('三爻发动，以本卦卦辞与变卦卦辞合断，取中间动爻爻辞为参考。')
        result.append('')
        lines = data.get('lines', [1]*6)
        for m, yt in zip(moving_lines, moving_yao_texts):
            result.append(f'第{m}爻（{yao_label(m, lines[m-1])}）：「{yt}」')
        result.append('')
        result.append('三爻动，事情正处于较大变化之中。本卦与变卦合参，以观事态走向。')
    elif count == 4:
        result.append('四爻发动，以变卦中二静爻爻辞断之。')
        result.append('')
        static_lines = [i+1 for i in range(6) if (i+1) not in moving_lines]
        lines = data.get('lines', [1]*6)
        for m in static_lines:
            result.append(f'静爻第{m}爻（{yao_label(m, lines[m-1])}）')
        result.append('')
        result.append('四爻皆动，变动甚多，事情正在经历重大转变。以变卦静爻观其定数。')
    elif count == 5:
        result.append('五爻发动，以变卦中唯一静爻爻辞断之。')
        result.append('')
        static_lines = [i+1 for i in range(6) if (i+1) not in moving_lines]
        if static_lines:
            m = static_lines[0]
            lines = data.get('lines', [1]*6)
            result.append(f'唯一静爻为第{m}爻（{yao_label(m, lines[m-1])}），此为乱中取静之关键。')
        result.append('')
        result.append('五爻皆动，局势动荡不安。唯有此静爻可为依凭，需仔细把握。')
    else:
        result.append('六爻皆动，以变卦卦辞断之。')
        result.append('')
        if hex_name in ['乾', '坤']:
            if hex_name == '乾':
                result.append('乾卦六爻皆动，用「用九：见群龙无首，吉。」')
                result.append('阳极变阴，刚极生柔。群龙无首者，不以刚强居先，谦逊柔和则吉。')
            else:
                result.append('坤卦六爻皆动，用「用六：利永贞。」')
                result.append('阴极变阳，柔极生刚。利永贞者，守持正道则可获长远之利。')
        else:
            result.append(f'全局皆动，大势将变。以变卦{changed_name}之卦辞观其终局。')
    result.append('')

    if changed_name:
        result.append('【变卦分析】')
        result.append(f'变卦：{changed_name}')
        result.append(f'卦辞：「{changed_guaci}」')
        result.append(f'象曰：{changed_xiang}')
        result.append('')
        result.append('变卦代表事情的最终走向和发展方向。')
        if count <= 2:
            result.append('动爻不多，变化有迹可循，变卦所示即为事情发展的趋势。')
        else:
            result.append('动爻众多，变化剧烈，变卦所示为乱局中的最终归宿。')
        result.append('')

    if mutual_name:
        result.append('【互卦分析】')
        result.append(f'互卦：{mutual_name}')
        result.append(f'卦辞：「{mutual_guaci}」')
        result.append('')
        result.append('互卦代表事情的内在趋势和隐藏因素，揭示事物发展的中间过程。')
        result.append('')

    result.append('【综合建议】')

    if count == 0:
        result.append(f'卦象平稳，以本卦卦辞「{hex_guaci}」判断。')
        result.append('此卦无动爻，事情发展平稳，无大起大落。可按当前方向稳步推进，不宜冒进。')
        result.append('')
        result.append('行动建议：守成为上，静待时机。维持现状，按既有节奏推进即可。')
    elif count == 1:
        m = moving_lines[0]
        yt = moving_yao_texts[0] if moving_yao_texts else ''
        result.append(f'以第{m}爻动爻爻辞为核心判断。')
        result.append('')
        result.append('一爻发动，事情变化有明确的指向。')
        result.append(f'动爻爻辞「{yt}」即为关键指引。')
        result.append('')
        result.append('行动建议：仔细揣摩此爻辞的含义，从中找到应对之策。顺势而为，在变化中把握方向。')
        if m <= 3:
            result.append('动爻在内卦，变化源于自身，宜从自身调整入手。')
        else:
            result.append('动在外卦，变化来自外部，宜关注外界信号，灵活应对。')
    elif count <= 3:
        result.append(f'{count}爻发动，事情正处于变化之中。')
        result.append('')
        result.append('多动爻显示事情正在经历调整。需综合各动爻辞，结合变卦卦辞，全面判断事态走向。')
        result.append('')
        result.append('行动建议：沉着冷静，不被眼前变化打乱阵脚。把握核心方向，在变化中寻找不变的根基。以不变应万变，方为上策。')
    else:
        result.append(f'{count}爻发动，局势变化剧烈。')
        result.append('')
        result.append('多数爻动，说明事情正处于重大转折之中。此时不宜轻举妄动，宜静观其变。')
        result.append('')
        result.append('行动建议：以静制动，不宜此时做重大决定。待局势明朗后再行行动。当前宜观察、宜等待、宜守不宜进。')

    if changed_name:
        result.append('')
        result.append(f'趋势展望：变卦{changed_name}暗示事情的最终走向。「{changed_guaci}」，需以此为导向，调整当前策略。')

    return '\n'.join(result)


# ===== HTTP 服务器 =====
class DivinationHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=HTML_DIR, **kwargs)

    def do_POST(self):
        if self.path == '/api/interpret':
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            data = json.loads(body)

            method = data.get('method', '')
            if method == 'meihua':
                result = interpret_meihua(data)
            else:
                result = interpret_liuyao(data)

            response = json.dumps({
                'success': True,
                'interpretation': result,
                'source': 'local'
            }, ensure_ascii=False)

            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(response.encode('utf-8'))
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        print(f"[{self.log_date_time_string()}] {format % args}")


if __name__ == '__main__':
    with socketserver.TCPServer(("", PORT), DivinationHandler) as httpd:
        print(f"周易占卜服务器已启动：http://localhost:{PORT}")
        print(f"本地解卦引擎：基于梅花易数体用生克与六爻动爻断法")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n服务器已停止")
