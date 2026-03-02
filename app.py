import streamlit as st
import pandas as pd
import random



# 简单密码保护（生产环境建议用更强的方案）
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    password = st.text_input("请输入访问密码", type="password")
    if st.button("登录"):
        if password == "123":  # ← 改成你和朋友约好的密码
            st.session_state.authenticated = True
            st.rerun()
        else:
            st.error("密码错误")
    st.stop()  # 没通过就停在这里

st.set_page_config(page_title="英国首相危机模拟", layout="wide", page_icon="🇬🇧")
st.title("🇬🇧 英国首相：解决财政赤字危机")

# ==================== 初始化 ====================
if 'df' not in st.session_state:
    st.session_state.df = pd.read_csv('characters.csv')
    st.session_state.unlocked = {row['ID']: False for _, row in st.session_state.df.iterrows()}
    st.session_state.revealed_scandals = {row['ID']: None for _, row in st.session_state.df.iterrows()}

if 'deficit_progress' not in st.session_state:
    st.session_state.deficit_progress = 0
if 'turn' not in st.session_state:
    st.session_state.turn = 1
if 'logs' not in st.session_state:
    st.session_state.logs = []
if 'current_person_id' not in st.session_state:
    st.session_state.current_person_id = None
if 'interacted_this_turn' not in st.session_state:
    st.session_state.interacted_this_turn = False

# 新增：彻底的游戏结束控制
if 'game_over' not in st.session_state:
    st.session_state.game_over = False
    st.session_state.game_over_reason = ""
    st.session_state.last_dialogue = ""   # 让对话永久可见

# 全局统计
if 'stats' not in st.session_state:
    st.session_state.stats = {
        'gifts': 0, 'drinks': 0, 'dismissals': 0, 'agents_total': 0,
        'investigations': 0, 'scandal_uses': 0, 'helps': 0
    }

df = st.session_state.df

# ==================== 游戏结束/胜利检查（最优先执行） ====================
if st.session_state.game_over:
    st.error(st.session_state.game_over_reason)
    st.stop()

if st.session_state.deficit_progress >= 100:
    st.balloons()
    st.success("🎉 **胜利！** 你成功解决英国财政赤字危机，连任首相！")
    st.stop()

# ==================== 工具函数 ====================
def get_relation_emoji(rel):
    if rel >= 90: return "❤️❤️❤️❤️"
    elif rel >= 70: return "❤️❤️❤️"
    elif rel >= 50: return "❤️❤️"
    elif rel >= 30: return "❤️"
    elif rel >= 10: return "😐"
    else: return "😠"

def check_game_over():
    commanders = df[df['类型'] == '指挥官']
    if not commanders.empty and (commanders['关系'] <= 0).any():
        st.session_state.game_over = True
        st.session_state.game_over_reason = "💀 **游戏结束**：指挥官与你彻底决裂，你被暗杀！"
        st.rerun()
    
    ministers = df[df['类型'] == '部长']
    if not ministers.empty and (ministers['关系'] <= 0).any():
        st.session_state.game_over = True
        st.session_state.game_over_reason = "⚖️ **游戏结束**：议会发起弹劾，你被迫下台！"
        st.rerun()

def generate_new_character():
    names = ["李维", "张伟", "王芳", "刘娜", "陈军", "赵雷", "孙丽", "周涛", "爱德华", "亨利"]
    types = ["指挥官", "企业家", "科学家", "部长"]
    titles = ["陆军总司令", "军工集团老板", "军事研发主任", "经济部长", "财政大臣"]
    return {
        "ID": int(df['ID'].max() + 1),
        "名字": random.choice(names),
        "类型": random.choice(types),
        "称呼": random.choice(titles),
        "关系": random.randint(20, 60),
        "政绩": random.randint(10, 95),
        "力量": random.randint(5, 95),
        "声望": random.randint(10, 95),
        "安全": random.randint(20, 95),
        "贪婪": random.randint(0, 95),
        "丑闻": random.choice([0,1]),
        "丑闻名字": random.choice(["酒驾","偷税","贪污","性丑闻","洗钱"]) if random.random()<0.7 else "void",
        "丑闻真实性": random.choice([0,1]),
    }

# ==================== 侧边栏 ====================
with st.sidebar:
    st.header(f"第 {st.session_state.turn} 回合")
    st.progress(min(1.0, st.session_state.deficit_progress / 100), text=f"解决财政赤字进度：{st.session_state.deficit_progress}%")
    
    if st.button("➡️ 推进到下一回合", type="primary", disabled=not st.session_state.interacted_this_turn):
        st.session_state.turn += 1
        st.session_state.interacted_this_turn = False
        st.session_state.current_person_id = None
        st.session_state.last_dialogue = ""
        st.rerun()

    st.subheader("📊 全局统计")
    st.write(f"送礼次数：**{st.session_state.stats['gifts']}**")
    st.write(f"喝酒次数：**{st.session_state.stats['drinks']}**")
    st.write(f"解雇次数：**{st.session_state.stats['dismissals']}**")
    st.write(f"派出特工总数：**{st.session_state.stats['agents_total']}**")
    st.write(f"调查次数：**{st.session_state.stats['investigations']}**")
    st.write(f"利用丑闻次数：**{st.session_state.stats['scandal_uses']}**")
    st.write(f"请求帮忙次数：**{st.session_state.stats['helps']}**")

    st.subheader("行动记录")
    for log in reversed(st.session_state.logs[-10:]):
        st.caption(log)

# ==================== 主界面 ====================
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("内阁成员列表（数字已掩盖）")
    display_df = df.copy()
    display_df['关系'] = display_df['关系'].apply(get_relation_emoji)
    display_df = display_df[['ID', '名字', '类型', '称呼', '关系']]
    st.dataframe(display_df, hide_index=True, use_container_width=True)

    selected_name = st.selectbox("选择要交流的对象", df['名字'].tolist())
    selected_id = df.loc[df['名字'] == selected_name, 'ID'].iloc[0]
    st.session_state.current_person_id = selected_id

# ==================== 互动面板 ====================
with col2:
    if st.session_state.current_person_id:
        person = df.loc[df['ID'] == st.session_state.current_person_id].iloc[0]
        unlocked = st.session_state.unlocked.get(person['ID'], False)
        revealed_scandal = st.session_state.revealed_scandals.get(person['ID'])

        st.subheader(f"正在与 **{person['名字']}**（{person['称呼']}）交流")

        # 显示上次对话（关键修复）
        if st.session_state.last_dialogue:
            st.info(st.session_state.last_dialogue)

        col_a, col_b = st.columns(2)
        with col_a:
            st.metric("关系", get_relation_emoji(person['关系']))
        with col_b:
            st.metric("力量", person['力量'])

        st.write("**已知属性**")
        if unlocked:
            st.write(f"政绩:{person['政绩']} | 力量:{person['力量']} | 声望:{person['声望']} | 安全:{person['安全']} | 贪婪:{person['贪婪']}")
        else:
            st.write("政绩:??? | 力量:??? | 声望:??? | 安全:??? | 贪婪:???")

        if revealed_scandal:
            st.info(f"📌 已揭露丑闻：**{revealed_scandal}**")

        st.divider()

        if st.session_state.interacted_this_turn:
            st.warning("本回合已完成一次互动，请点击左侧「推进到下一回合」")
        else:
            # 动态选项：只有关系≥70才显示“请求帮忙”
            options = ["送少量礼物", "送中等礼物", "送大量礼物", 
                       "喝咖啡", "喝酒", "调查情报（派出特工）", 
                       "利用丑闻", "解雇（危险！）"]
            if person['关系'] >= 70:
                options.insert(7, "请求帮忙达成目标")

            action = st.radio("选择本次互动方式", options)

            if st.button("执行互动", type="primary"):
                log = f"第{st.session_state.turn}回合 对 {person['名字']} "
                st.session_state.last_dialogue = ""   # 先清空

                # ==================== 请求帮忙（完整修复） ====================
                if action == "请求帮忙达成目标":
                    st.session_state.stats['helps'] += 1
                    progress_add = int(person['力量'])                    # ← 使用力量值
                    opposite = random.random() < 0.22

                    if person['类型'] == '指挥官':
                        dialogue = "我同意削减军费，支持你的赤字计划！" if not opposite else "我不同意削减军费！反而要增加军费开支！"
                    elif person['类型'] == '部长':
                        dialogue = "我帮你削减福利开支，马上执行！" if not opposite else "我不同意削减福利，反而要扩大福利支出！"
                    elif person['类型'] == '企业家':
                        dialogue = "我同意增加企业税收，帮助国家度过难关！" if not opposite else "我不同意增加企业税收，反而要减税刺激经济！"
                    else:
                        dialogue = "我愿意提供支持！" if not opposite else "我拒绝提供任何支持！"

                    st.session_state.last_dialogue = f"💬 **{person['名字']} 说**：{dialogue}"

                    if opposite:
                        st.session_state.deficit_progress = max(0, st.session_state.deficit_progress - progress_add)
                        log += f"请求帮忙 → **反效果**！进度 -{progress_add}"
                    else:
                        st.session_state.deficit_progress += progress_add
                        log += f"请求帮忙成功！进度 +{progress_add}（力量值）"

                # ==================== 其他互动（保持你之前的所有功能） ====================
                elif action.startswith("送"):
                    amount = {"送少量礼物":10, "送中等礼物":25, "送大量礼物":40}[action]
                    df.loc[df['ID'] == person['ID'], '关系'] += amount
                    log += f"{action} +{amount}关系"
                    st.session_state.stats['gifts'] += 1

                elif action == "喝咖啡":
                    df.loc[df['ID'] == person['ID'], '关系'] += 8
                    log += "喝咖啡 +8关系"

                elif action == "喝酒":
                    df.loc[df['ID'] == person['ID'], '关系'] += 20
                    st.session_state.stats['drinks'] += 1
                    if random.random() < 0.6:
                        log += "喝酒 +20关系 → **喝醉！强制结束回合**"
                        st.session_state.interacted_this_turn = True
                        st.session_state.turn += 1
                    else:
                        log += "喝酒 +20关系"

                elif action == "调查情报（派出特工）":
                    num_agents = st.slider("派出特工数量（0-10）", 0, 10, 3)
                    success_rate = min(95, 30 + num_agents * 7)
                    st.session_state.stats['agents_total'] += num_agents
                    st.session_state.stats['investigations'] += 1
                    if random.randint(1, 100) <= success_rate:
                        st.session_state.unlocked[person['ID']] = True
                        if person['丑闻名字'] not in ["void", "viod", ""]:
                            st.session_state.revealed_scandals[person['ID']] = person['丑闻名字']
                            log += f"调查成功！揭露丑闻：{person['丑闻名字']}"
                        else:
                            log += "调查成功！属性已解锁"
                    else:
                        log += f"调查失败（派出{num_agents}特工）"

                elif action == "利用丑闻":
                    st.session_state.stats['scandal_uses'] += 1
                    if person.get('丑闻真实性', 0) == 1:
                        df.loc[df['ID'] == person['ID'], '关系'] += 100
                        log += "利用丑闻成功！关系 +100"
                    else:
                        df.loc[df['ID'] == person['ID'], '关系'] -= 100
                        log += "利用丑闻失败！关系 -100"

                elif action == "解雇（危险！）":
                    st.session_state.stats['dismissals'] += 1
                    new_char = generate_new_character()
                    df = df[df['ID'] != person['ID']].reset_index(drop=True)
                    df = pd.concat([df, pd.DataFrame([new_char])], ignore_index=True)
                    st.session_state.df = df
                    log += "解雇并招募新人"
                    st.rerun()

                st.session_state.logs.append(log)
                st.session_state.interacted_this_turn = True
                check_game_over()
                st.rerun()

# 胜利检查
if st.session_state.deficit_progress >= 100:
    st.session_state.game_over = False  # 防止胜利后又触发死亡
    st.rerun()