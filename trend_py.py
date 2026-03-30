import streamlit as st
import pandas as pd
import google.generativeai as genai
import plotly.express as px
import json
import time

# ==========================================
# 1. 配置与初始化
# ==========================================
st.set_page_config(page_title="AI 游戏品类趋势雷达", layout="wide")

# 【非常重要】请务必在这里填入你真实的 API Key！
YOUR_API_KEY = st.secrets["GEMINI_API_KEY"]

def init_gemini():
    genai.configure(api_key=YOUR_API_KEY)
    return genai.GenerativeModel('gemini-2.5-flash')

# ==========================================
# 2. 模拟爬虫数据 (MVP 核心基建)
# ==========================================
@st.cache_data
def get_mock_store_data():
    data = [
        {"game_name": "Zombie Survivor.io", "rank_up": 45, "reviews": "Great game, love the vampire survivors like gameplay. The roguelike skill drops are very addictive. Lots of enemies on screen. Just too many ads."},
        {"game_name": "Merge Mansion & Decor", "rank_up": 32, "reviews": "I like the merge mechanics to get new items. Decorating the room is relaxing. But energy runs out too fast. Good casual puzzle game."},
        {"game_name": "Dog Rescue - Draw to Save", "rank_up": 88, "reviews": "The draw line mechanic to save the dog from bees is hilarious. Stupid but fun hypercasual game. Ads after every single level though."},
        {"game_name": "Kingdom Guard: Tower Defense", "rank_up": 15, "reviews": "Good TD game. Merging soldiers to upgrade them is a nice touch. PVP alliance battles are pay to win."},
        {"game_name": "Water Sort Puzzle - Color", "rank_up": 50, "reviews": "Very brain burning sorting puzzle. Pouring water is satisfying. Good ASMR feel. Too many forced video ads."}
    ]
    return pd.DataFrame(data)

# ==========================================
# 3. 强化版 AI 标签提取引擎
# ==========================================
def extract_tags_with_ai(model, game_name, reviews):
    prompt = f"""
    作为资深游戏产品专家，请阅读以下游戏的评论片段，提取 2 到 3 个最能代表其核心玩法或体验的“微标签”（如：肉鸽割草、融合三消、画线解谜、ASMR等）。
    并评估玩家对该玩法的正向程度（情绪得分：0.1 到 1.0）。
    
    游戏名称: {game_name}
    玩家评论: {reviews}
    
    必须输出严格的 JSON 数组格式，例子如下：
    [
        {{"tag": "肉鸽割草", "sentiment": 0.8}}
    ]
    """
    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        
        # 强力清洗逻辑：应对大模型可能乱加 Markdown 代码块的情况
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()
            
        return json.loads(text)
    except Exception as e:
        # 【核心修改】将最真实的报错信息直接抛到网页上给我们看
        st.error(f"🚨 分析游戏 [{game_name}] 时遇到真实报错:\n {str(e)}")
        return []

# ==========================================
# 4. 主界面与交互
# ==========================================
st.title("🎯 AI 游戏微创新品类趋势雷达 (MVP)")
st.markdown("基于榜单飙升产品与玩家评论的自动打标系统")

df_mock = get_mock_store_data()
model = init_gemini()

col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("1. 原始应用商店异动数据")
    st.dataframe(df_mock, hide_index=True)
    run_ai = st.button("🚀 启动 AI 标签提取与趋势计算", type="primary")

if run_ai:
    with st.spinner("AI 正在深度阅读评论并提取核心玩法标签..."):
        all_tags_data = []
        
        for index, row in df_mock.iterrows():
            ai_result = extract_tags_with_ai(model, row['game_name'], row['reviews'])
            
            for item in ai_result:
                all_tags_data.append({
                    "Game": row['game_name'],
                    "Tag": item.get("tag", "未知"),
                    "Sentiment": item.get("sentiment", 0),
                    "Rank_Up": row['rank_up']
                })
            time.sleep(1.5) # 放宽限流等待时间
            
        df_tags = pd.DataFrame(all_tags_data)
        
        if not df_tags.empty:
            trend_summary = df_tags.groupby("Tag").agg(
                Mention_Count=('Game', 'count'),
                Avg_Rank_Up=('Rank_Up', 'mean'),
                Avg_Sentiment=('Sentiment', 'mean')
            ).reset_index()
            
            trend_summary['Trend_Score'] = (trend_summary['Avg_Rank_Up'] * trend_summary['Mention_Count'] * trend_summary['Avg_Sentiment']).round(2)
            
            with col2:
                st.subheader("2. AI 趋势捕捉雷达图")
                fig = px.scatter(
                    trend_summary, 
                    x="Mention_Count", 
                    y="Avg_Rank_Up", 
                    size="Trend_Score", 
                    color="Tag",
                    hover_name="Tag",
                    text="Tag",
                    size_max=40,
                    title="🔥 气泡越大、越靠右上角，越是高潜爆发玩法"
                )
                fig.update_traces(textposition='top center')
                st.plotly_chart(fig, use_container_width=True)
                
                st.subheader("3. 高潜玩法标签量化表")
                st.dataframe(trend_summary.sort_values(by="Trend_Score", ascending=False), hide_index=True)
        else:
            st.warning("⚠️ 最终未能生成任何有效数据，请查看上方的具体报错信息。")