import streamlit as st
import sqlite3
import datetime
import time
import random
import plotly.express as px
import plotly.graph_objects as go
from textblob import TextBlob
import pandas as pd
import json
import requests
import os

# Configure page
st.set_page_config(
    page_title="MindSpace - Your Safe Haven",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for youth-friendly design
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    .feature-card {
        background: #f8f9fa;
        padding: 1.5rem;
        border-radius: 10px;
        border-left: 4px solid #667eea;
        margin: 1rem 0;
    }
    .mood-emoji {
        font-size: 2rem;
        margin: 0.5rem;
        cursor: pointer;
    }
    .breathing-circle {
        width: 200px;
        height: 200px;
        border-radius: 50%;
        margin: 2rem auto;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.2rem;
        color: white;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Database setup
def init_db():
    conn = sqlite3.connect('mindspace.db')
    c = conn.cursor()
    
    # Journal entries table
    c.execute('''CREATE TABLE IF NOT EXISTS journal_entries
                 (id INTEGER PRIMARY KEY, date TEXT, content TEXT, mood TEXT, sentiment REAL)''')
    
    # Positive memories table
    c.execute('''CREATE TABLE IF NOT EXISTS positive_memories
                 (id INTEGER PRIMARY KEY, date TEXT, title TEXT, content TEXT, tags TEXT)''')
    
    # Wellness challenges table
    c.execute('''CREATE TABLE IF NOT EXISTS challenges_completed
                 (id INTEGER PRIMARY KEY, date TEXT, challenge TEXT, points INTEGER)''')
    
    # Mood tracking table
    c.execute('''CREATE TABLE IF NOT EXISTS mood_tracking
                 (id INTEGER PRIMARY KEY, date TEXT, mood_score INTEGER, notes TEXT)''')
    
    conn.commit()
    conn.close()

# Initialize session state
if 'user_points' not in st.session_state:
    st.session_state.user_points = 0
if 'breathing_active' not in st.session_state:
    st.session_state.breathing_active = False
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

# Sentiment analysis
def analyze_sentiment(text):
    blob = TextBlob(text)
    polarity = blob.sentiment.polarity
    if polarity > 0.1:
        return "positive", polarity
    elif polarity < -0.1:
        return "negative", polarity
    else:
        return "neutral", polarity

# AI API Configuration
def setup_ai_apis():
    """Setup multiple free AI API options"""
    st.sidebar.markdown("### 🤖 AI Settings")
    
    ai_option = st.sidebar.selectbox("Choose AI Provider:", [
        "Groq (Recommended - Fast & Free)",
        "Hugging Face (Free)",
        "Local Fallback (No API needed)"
    ])
    
    api_key = None
    if ai_option == "Groq (Recommended - Fast & Free)":
        api_key = st.sidebar.text_input("Groq API Key (free at groq.com):", type="password")
        if not api_key:
            st.sidebar.info("🔑 Get free API key at groq.com")
    
    return ai_option, api_key

# Groq API Integration (Free & Fast)
def get_groq_response(user_input, sentiment, api_key):
    """Get response from Groq API"""
    try:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        system_prompt = f"""You are MindBot, a supportive mental health companion for young people. 

Guidelines:
- Be warm, empathetic, and encouraging
- Use youth-friendly language and emojis
- Keep responses under 150 words
- Focus on coping strategies and positivity
- If someone mentions serious mental health crisis, gently suggest professional help
- The user's current sentiment is: {sentiment}

Respond supportively to their message."""

        data = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ],
            "model": "llama3-8b-8192",
            "max_tokens": 200,
            "temperature": 0.7
        }
        
        response = requests.post("https://api.groq.com/openai/v1/chat/completions", 
                               headers=headers, json=data, timeout=10)
        
        if response.status_code == 200:
            return response.json()["choices"][0]["message"]["content"]
        else:
            return "I'm having trouble connecting right now, but I'm here for you! 💙 How about we try a breathing exercise?"
            
    except Exception as e:
        return "I'm here to listen, even if my responses are simple right now. You matter! 🌟"

# Hugging Face API Integration (Free)
def get_huggingface_response(user_input, sentiment):
    """Get response from Hugging Face Inference API"""
    try:
        api_url = "https://api-inference.huggingface.co/models/microsoft/DialoGPT-medium"
        
        response = requests.post(api_url, 
                               json={"inputs": user_input},
                               timeout=10)
        
        if response.status_code == 200:
            result = response.json()
            if isinstance(result, list) and result:
                bot_response = result[0].get("generated_text", "").replace(user_input, "").strip()
                if bot_response:
                    # Add supportive framing
                    return f"I hear you. {bot_response} Remember, you're doing great by reaching out! 💙"
        
        return get_fallback_response(user_input, sentiment)
        
    except Exception as e:
        return get_fallback_response(user_input, sentiment)

# Enhanced Fallback Responses
def get_fallback_response(user_input, sentiment):
    """Enhanced local responses when APIs aren't available"""
    user_lower = user_input.lower()
    
    # Crisis keywords - always prioritize safety
    crisis_words = ['suicide', 'kill myself', 'end it all', 'hurt myself', 'self harm']
    if any(word in user_lower for word in crisis_words):
        return """I'm really concerned about you. Please reach out to someone who can help:
        
🆘 Crisis Text Line: Text HOME to 741741
📞 National Suicide Prevention: 988
💙 You matter, and there are people who want to help you through this."""
    
    # Contextual responses based on content
    anxiety_words = ['anxious', 'worried', 'nervous', 'panic', 'stress']
    sad_words = ['sad', 'depressed', 'down', 'lonely', 'empty']
    angry_words = ['angry', 'mad', 'furious', 'irritated', 'frustrated']
    
    if any(word in user_lower for word in anxiety_words):
        responses = [
            "Anxiety can feel overwhelming, but you're stronger than you think. 🌟 Have you tried our breathing exercise? It really helps!",
            "I understand that worried feeling. Let's focus on what you can control right now. What's one small thing that might help? 💙",
            "Anxiety is tough, but you're not alone. Would you like to try writing down what's worrying you? Sometimes that helps! 📝"
        ]
    elif any(word in user_lower for word in sad_words):
        responses = [
            "I hear that sadness in your words, and I want you to know it's okay to feel this way. 💙 What's been weighing on your heart?",
            "Those heavy feelings are valid. You're brave for sharing them with me. What usually helps you feel a little lighter? 🌱",
            "Sadness is part of being human, and you don't have to carry it alone. Have you checked out your positive memory vault lately? ✨"
        ]
    elif any(word in user_lower for word in angry_words):
        responses = [
            "That anger makes sense - something's really bothering you. 🔥 Want to talk about what's behind those feelings?",
            "Anger can be a signal that something needs to change. What's frustrating you most right now? 💪",
            "I can feel that intensity. Sometimes anger shows us what we care about. What matters most to you in this situation? ⚡"
        ]
    elif sentiment == "positive":
        responses = [
            "I love hearing this positive energy from you! 🌟 What's been the best part of your day?",
            "Your optimism is contagious! Keep shining that light! ✨ How can we build on this good feeling?",
            "This is beautiful to hear! 💙 What advice would you give to someone who's having a tough day?"
        ]
    else:
        responses = [
            "Thanks for sharing that with me. I'm here to listen. 💙 What's the most important thing on your mind right now?",
            "I appreciate you opening up. How are you taking care of yourself today? 🌱",
            "You're in a safe space here. What would help you feel supported right now? ✨"
        ]
    
    return random.choice(responses)

# Main AI Response Function
def get_ai_chatbot_response(user_input, sentiment, ai_option="Local Fallback", api_key=None):
    """Get AI response based on selected provider"""
    
    if ai_option == "Groq (Recommended - Fast & Free)" and api_key:
        return get_groq_response(user_input, sentiment, api_key)
    elif ai_option == "Hugging Face (Free)":
        return get_huggingface_response(user_input, sentiment)
    else:
        return get_fallback_response(user_input, sentiment)

# Unique Feature 1: Gamified Wellness Challenges
def wellness_challenges():
    st.markdown("### 🎮 Daily Wellness Challenges")
    
    challenges = [
        {"name": "Gratitude Warrior", "desc": "List 3 things you're grateful for", "points": 10},
        {"name": "Kindness Hero", "desc": "Do something kind for someone else", "points": 15},
        {"name": "Nature Explorer", "desc": "Spend 10 minutes outside", "points": 12},
        {"name": "Mindful Moment", "desc": "Practice 5 minutes of mindfulness", "points": 8},
        {"name": "Creative Soul", "desc": "Create something (draw, write, sing)", "points": 20},
        {"name": "Movement Master", "desc": "Do any physical activity for 15 minutes", "points": 15},
        {"name": "Connection Keeper", "desc": "Reach out to a friend or family member", "points": 18}
    ]
    
    today_challenge = challenges[datetime.datetime.now().day % len(challenges)]
    
    col1, col2 = st.columns([2, 1])
    with col1:
        st.markdown(f"**Today's Challenge: {today_challenge['name']}**")
        st.write(today_challenge['desc'])
    with col2:
        st.metric("Points", f"⭐ {today_challenge['points']}")
    
    if st.button("Mark Challenge Complete! 🎉"):
        conn = sqlite3.connect('mindspace.db')
        c = conn.cursor()
        today = datetime.date.today().isoformat()
        c.execute("INSERT INTO challenges_completed (date, challenge, points) VALUES (?, ?, ?)",
                  (today, today_challenge['name'], today_challenge['points']))
        conn.commit()
        conn.close()
        st.session_state.user_points += today_challenge['points']
        st.success(f"Amazing! You earned {today_challenge['points']} points! 🌟")
        st.balloons()

# Unique Feature 2: AI-Generated Motivational Art & Quotes
def motivational_content():
    st.markdown("### 🎨 Daily Inspiration")
    
    quotes = [
        "Your mental health is a priority. Your happiness is essential. Your self-care is a necessity.",
        "Progress, not perfection. Every small step counts.",
        "You are stronger than you think and more loved than you know.",
        "Healing is not linear. Be patient with yourself.",
        "Your story isn't over yet. Keep writing.",
        "It's okay to not be okay. It's not okay to stay that way without seeking help.",
        "You matter. Your feelings matter. Your voice matters."
    ]
    
    colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7', '#DDA0DD', '#98D8C8']
    
    daily_quote = quotes[datetime.datetime.now().day % len(quotes)]
    daily_color = colors[datetime.datetime.now().day % len(colors)]
    
    st.markdown(f"""
    <div style="background: linear-gradient(45deg, {daily_color}, {colors[(datetime.datetime.now().day + 1) % len(colors)]});
                padding: 2rem; border-radius: 15px; text-align: center; color: white; 
                font-size: 1.2rem; font-weight: bold; box-shadow: 0 4px 15px rgba(0,0,0,0.2);">
        "{daily_quote}"
    </div>
    """, unsafe_allow_html=True)
    
    if st.button("Generate New Inspiration ✨"):
        new_quote = random.choice(quotes)
        new_color = random.choice(colors)
        st.markdown(f"""
        <div style="background: linear-gradient(45deg, {new_color}, {random.choice(colors)});
                    padding: 2rem; border-radius: 15px; text-align: center; color: white; 
                    font-size: 1.2rem; font-weight: bold; box-shadow: 0 4px 15px rgba(0,0,0,0.2);">
            "{new_quote}"
        </div>
        """, unsafe_allow_html=True)

# Unique Feature 3: Guided Breathing with Real-time Feedback
def breathing_exercise():
    st.markdown("### 🫁 Guided Breathing Exercise")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        if not st.session_state.breathing_active:
            if st.button("Start Breathing Exercise 🌬️", type="primary"):
                st.session_state.breathing_active = True
                st.rerun()
        else:
            st.markdown("### Follow the circle:")
            
            # Breathing animation placeholder
            breathing_container = st.empty()
            instruction_container = st.empty()
            
            cycle_steps = [
                ("Breathe in slowly...", "#4ECDC4", "🌬️ Inhale"),
                ("Hold...", "#45B7D1", "⏸️ Hold"),
                ("Breathe out slowly...", "#96CEB4", "💨 Exhale"),
                ("Hold...", "#FFEAA7", "⏸️ Hold")
            ]
            
            for i in range(3):  # 3 cycles
                for step, color, instruction in cycle_steps:
                    instruction_container.markdown(f"### {instruction}")
                    breathing_container.markdown(f"""
                    <div class="breathing-circle" style="background: {color};">
                        {step}
                    </div>
                    """, unsafe_allow_html=True)
                    time.sleep(2 if "Hold" in instruction else 4)
            
            st.success("Great job! You completed the breathing exercise! 🌟")
            st.session_state.breathing_active = False
            
            if st.button("How do you feel now?"):
                feeling_options = ["More relaxed 😌", "Calmer 🧘", "Centered 🎯", "Peaceful ☮️"]
                selected_feeling = st.radio("", feeling_options)
                st.write(f"Wonderful! Breathing exercises are a great tool. Remember this feeling! 💙")

# Unique Feature 4: Mood-Based Music Recommendations
def music_recommendations():
    st.markdown("### 🎵 Mood-Based Music Therapy")
    
    st.write("How are you feeling right now?")
    mood_cols = st.columns(5)
    
    moods = ["😊 Happy", "😢 Sad", "😰 Anxious", "😴 Tired", "😤 Angry"]
    selected_mood = None
    
    for i, mood in enumerate(moods):
        with mood_cols[i]:
            if st.button(mood):
                selected_mood = mood
    
    if selected_mood:
        music_suggestions = {
            "😊 Happy": ["Upbeat Pop Playlists", "Feel-Good Indie", "Celebration Songs", "Dance Music"],
            "😢 Sad": ["Gentle Acoustic", "Healing Instrumentals", "Comforting Ballads", "Nature Sounds"],
            "😰 Anxious": ["Calming Classical", "Meditation Music", "Soft Jazz", "Rain Sounds"],
            "😴 Tired": ["Energizing Beats", "Morning Motivation", "Workout Music", "Uplifting Rock"],
            "😤 Angry": ["Cathartic Rock", "Intense Instrumentals", "Workout Beats", "Emotional Release"]
        }
        
        suggestions = music_suggestions[selected_mood]
        
        st.markdown(f"### Perfect for your {selected_mood.split()[1]} mood:")
        for suggestion in suggestions:
            st.markdown(f"🎶 **{suggestion}**")
        
        st.info("💡 Tip: Music can be a powerful tool for emotional regulation. Try different genres and see what resonates with your current feelings!")

# Unique Feature 5: Positive Memory Vault
def positive_memory_vault():
    st.markdown("### 🏆 Positive Memory Vault")
    st.write("Store your happy memories and achievements to revisit on tough days!")
    
    tab1, tab2 = st.tabs(["💎 Add Memory", "📚 View Memories"])
    
    with tab1:
        memory_title = st.text_input("Give your memory a title:")
        memory_content = st.text_area("Describe your positive memory:")
        memory_tags = st.text_input("Tags (separate with commas):", placeholder="achievement, friends, family, success")
        
        if st.button("Save to Vault 💎") and memory_title and memory_content:
            conn = sqlite3.connect('mindspace.db')
            c = conn.cursor()
            today = datetime.date.today().isoformat()
            c.execute("INSERT INTO positive_memories (date, title, content, tags) VALUES (?, ?, ?, ?)",
                      (today, memory_title, memory_content, memory_tags))
            conn.commit()
            conn.close()
            st.success("Memory saved! 🌟")
    
    with tab2:
        conn = sqlite3.connect('mindspace.db')
        c = conn.cursor()
        memories = c.execute("SELECT * FROM positive_memories ORDER BY date DESC").fetchall()
        conn.close()
        
        if memories:
            for memory in memories[:5]:  # Show last 5
                with st.expander(f"✨ {memory[2]} ({memory[1]})"):
                    st.write(memory[3])
                    if memory[4]:
                        st.caption(f"Tags: {memory[4]}")
        else:
            st.write("No memories yet! Add your first positive memory above. 🌱")

# Main app
def main():
    init_db()
    
    # Header
    st.markdown("""
    <div class="main-header">
        <h1>🌱 MindSpace - Your Safe Haven</h1>
        <p>A supportive space for your mental wellness journey</p>
    </div>
    """, unsafe_allow_html=True)
    
    # Sidebar setup first
    st.sidebar.markdown("### 🧭 Navigation")
    page = st.sidebar.radio("Choose your space:", [
        "💬 Chat with Support Bot",
        "📓 Daily Journal",
        "🎮 Wellness Challenges", 
        "🎨 Daily Inspiration",
        "🫁 Breathing Exercise",
        "🎵 Music Therapy",
        "🏆 Memory Vault",
        "📊 Mood Analytics"
    ])
    
    # AI Setup in sidebar
    ai_option, api_key = setup_ai_apis()
    
    # User points display
    st.sidebar.markdown(f"### ⭐ Your Points: {st.session_state.user_points}")
    st.sidebar.progress(min(st.session_state.user_points / 100, 1.0))
    
    # Page routing
    if page == "💬 Chat with Support Bot":
        st.markdown("### 💬 AI Support Chat")
        
        # AI Status indicator
        if ai_option == "Groq (Recommended - Fast & Free)" and api_key:
            st.success("🤖 Connected to Groq AI - Dynamic responses enabled!")
        elif ai_option == "Hugging Face (Free)":
            st.info("🤗 Using Hugging Face AI - May take a moment to respond")
        else:
            st.warning("💭 Using enhanced local responses - Add API key for full AI power!")
        
        st.write("I'm here to listen and support you. Share what's on your mind! 💙")
        
        # Display chat history
        for chat in st.session_state.chat_history[-5:]:  # Show last 5 messages
            with st.chat_message("user"):
                st.write(chat['user'])
            with st.chat_message("assistant"):
                st.write(chat['bot'])
                st.caption(f"Mood detected: {chat['sentiment']}")
        
        # Chat input
        user_input = st.chat_input("What's on your mind?")
        
        if user_input:
            sentiment, polarity = analyze_sentiment(user_input)
            
            # Show user message immediately
            with st.chat_message("user"):
                st.write(user_input)
            
            # Show thinking indicator for AI
            with st.chat_message("assistant"):
                with st.spinner("MindBot is thinking..."):
                    bot_response = get_ai_chatbot_response(user_input, sentiment, ai_option, api_key)
                st.write(bot_response)
                st.caption(f"Mood detected: {sentiment}")
            
            # Save to chat history
            st.session_state.chat_history.append({
                "user": user_input,
                "bot": bot_response,
                "sentiment": sentiment
            })
            
            # Award points for chatting
            st.session_state.user_points += 2
            
        # Quick response buttons
        st.markdown("### Quick responses:")
        col1, col2, col3, col4 = st.columns(4)
        
        quick_responses = [
            "I'm feeling anxious today",
            "I had a great day!",
            "I'm struggling with something",
            "I need motivation"
        ]
        
        for i, quick_resp in enumerate(quick_responses):
            with [col1, col2, col3, col4][i]:
                if st.button(quick_resp, key=f"quick_{i}"):
                    sentiment, polarity = analyze_sentiment(quick_resp)
                    bot_response = get_ai_chatbot_response(quick_resp, sentiment, ai_option, api_key)
                    
                    st.session_state.chat_history.append({
                        "user": quick_resp,
                        "bot": bot_response,
                        "sentiment": sentiment
                    })
                    st.rerun()
    
    elif page == "📓 Daily Journal":
        st.markdown("### 📓 Daily Journal")
        st.write("Express your thoughts and feelings in a safe space.")
        
        journal_entry = st.text_area("How was your day?", height=200)
        mood_rating = st.slider("Rate your overall mood today:", 1, 10, 5)
        
        if st.button("Save Entry 📝") and journal_entry:
            sentiment, polarity = analyze_sentiment(journal_entry)
            
            conn = sqlite3.connect('mindspace.db')
            c = conn.cursor()
            today = datetime.date.today().isoformat()
            c.execute("INSERT INTO journal_entries (date, content, mood, sentiment) VALUES (?, ?, ?, ?)",
                      (today, journal_entry, str(mood_rating), polarity))
            c.execute("INSERT INTO mood_tracking (date, mood_score, notes) VALUES (?, ?, ?)",
                      (today, mood_rating, journal_entry[:100]))
            conn.commit()
            conn.close()
            
            st.success("Journal entry saved! 🌟")
            st.session_state.user_points += 5
    
    elif page == "🎮 Wellness Challenges":
        wellness_challenges()
    
    elif page == "🎨 Daily Inspiration":
        motivational_content()
    
    elif page == "🫁 Breathing Exercise":
        breathing_exercise()
    
    elif page == "🎵 Music Therapy":
        music_recommendations()
    
    elif page == "🏆 Memory Vault":
        positive_memory_vault()
    
    elif page == "📊 Mood Analytics":
        st.markdown("### 📊 Your Wellness Journey")
        
        conn = sqlite3.connect('mindspace.db')
        mood_data = pd.read_sql_query("SELECT * FROM mood_tracking ORDER BY date", conn)
        conn.close()
        
        if not mood_data.empty:
            mood_data['date'] = pd.to_datetime(mood_data['date'])
            
            fig = px.line(mood_data, x='date', y='mood_score', 
                         title='Your Mood Trends Over Time',
                         labels={'mood_score': 'Mood Rating (1-10)', 'date': 'Date'})
            fig.update_traces(line_color='#667eea', line_width=3)
            st.plotly_chart(fig, use_container_width=True)
            
            avg_mood = mood_data['mood_score'].mean()
            st.metric("Average Mood Rating", f"{avg_mood:.1f}/10")
            
        else:
            st.write("Start journaling to see your mood trends! 📈")

if __name__ == "__main__":
    main()