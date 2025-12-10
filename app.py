from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.units import inch
import io
import streamlit as st
from openai import OpenAI
import json
from datetime import datetime
import io
import speech_recognition as sr
import threading
import queue
import time
from gtts import gTTS
import os
import pyttsx3
import pygame


# Configure page
st.set_page_config(
    page_title="Medical Assistant System - Assessment Language",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #1e3a8a 0%, #3730a3 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    .vitals-container {
        background-color: #f8fafc;
        padding: 1.5rem;
        border-radius: 10px;
        border: 1px solid #e2e8f0;
        margin-bottom: 1rem;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 10px;
        margin-bottom: 1rem;
        border-left: 4px solid #3730a3;
        color: #1f2937 !important;
        font-size: 16px;
        line-height: 1.6;
    }
    .user-message {
        background-color: #dbeafe;
        border-left-color: #2563eb;
        color: #1e40af !important;
    }
    .assistant-message {
        background-color: #f0fdf4;
        border-left-color: #059669;
        color: #047857 !important;
    }
    .urdu-text {
        font-family: 'Noto Nastaliq Urdu', 'Jameel Noori Nastaleeq', 'Times New Roman', serif;
        font-size: 18px;
        line-height: 2;
        direction: rtl;
        text-align: right;
    }
    .voice-controls {
        background-color: #fef7ff;
        padding: 1.5rem;
        border-radius: 10px;
        border: 2px solid #e879f9;
        margin-bottom: 1rem;
    }
    .listening-indicator {
        background-color: #dc2626;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        animation: pulse 2s infinite;
        text-align: center;
        margin: 1rem 0;
    }
    .language-indicator {
        background-color: #059669;
        color: white;
        padding: 0.3rem 1rem;
        border-radius: 15px;
        font-size: 14px;
        font-weight: bold;
        display: inline-block;
        margin-bottom: 0.5rem;
    }
    .urdu-lang {
        background-color: #dc2626;
    }
    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.5; }
        100% { opacity: 1; }
    }
    .voice-button-active {
        background-color: #dc2626 !important;
        color: white !important;
    }
    .medical-note {
        background-color: #fefefe;
        padding: 1.5rem;
        border-radius: 10px;
        border: 2px solid #e5e7eb;
        font-family: 'Courier New', monospace;
        white-space: pre-wrap;
    }
    .step-indicator {
        display: flex;
        justify-content: center;
        margin-bottom: 2rem;
    }
    .step {
        padding: 0.5rem 1rem;
        margin: 0 0.5rem;
        border-radius: 20px;
        font-weight: bold;
    }
    .step-active {
        background-color: #3730a3;
        color: white;
    }
    .step-completed {
        background-color: #059669;
        color: white;
    }
    .step-pending {
        background-color: #e5e7eb;
        color: #6b7280;
    }
    .speaking-indicator {
        background-color: #059669;
        color: white;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        text-align: center;
        margin: 1rem 0;
        animation: fadeInOut 2s infinite;
    }
    @keyframes fadeInOut {
        0%, 100% { opacity: 0.7; }
        50% { opacity: 1; }
    }
    .language-selector {
        background-color: #f1f5f9;
        padding: 1rem;
        border-radius: 8px;
        margin-bottom: 1rem;
        border: 2px solid #cbd5e1;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
def initialize_session_state():
    if 'current_step' not in st.session_state:
        st.session_state.current_step = 'patient_info'
    if 'patient_data' not in st.session_state:
        st.session_state.patient_data = {}
    if 'vitals' not in st.session_state:
        st.session_state.vitals = {}
    if 'conversation' not in st.session_state:
        st.session_state.conversation = []
    if 'medical_note' not in st.session_state:
        st.session_state.medical_note = ""
    if 'assessment_complete' not in st.session_state:
        st.session_state.assessment_complete = False
    if 'voice_enabled' not in st.session_state:
        st.session_state.voice_enabled = True
        st.session_state.speech_recognizer = setup_voice_components()
    if 'is_listening' not in st.session_state:
        st.session_state.is_listening = False
    if 'is_speaking' not in st.session_state:
        st.session_state.is_speaking = False
    if 'speech_recognizer' not in st.session_state:
        st.session_state.speech_recognizer = None
    if 'pending_speech' not in st.session_state:
        st.session_state.pending_speech = None
    if 'assessment_language' not in st.session_state:
        st.session_state.assessment_language = 'English'
    if 'pending_speech_language' not in st.session_state:
        st.session_state.pending_speech_language = 'English'
    
    # Appointment-related states
    if 'appointment_recommendations' not in st.session_state:
        st.session_state.appointment_recommendations = None
    if 'appointment_booked' not in st.session_state:
        st.session_state.appointment_booked = False
    if 'appointment_details' not in st.session_state:
        st.session_state.appointment_details = None
    if 'waiting_for_appointment_response' not in st.session_state:
        st.session_state.waiting_for_appointment_response = False
    if 'waiting_for_appointment_selection' not in st.session_state:
        st.session_state.waiting_for_appointment_selection = False
    if 'appointment_date_time_collected' not in st.session_state:
        st.session_state.appointment_date_time_collected = False
    if 'patient_preferred_date' not in st.session_state:
        st.session_state.patient_preferred_date = None
    if 'patient_preferred_time' not in st.session_state:
        st.session_state.patient_preferred_time = None
    if 'complexity_assessed' not in st.session_state:
        st.session_state.complexity_assessed = False
    if 'symptom_complexity' not in st.session_state:
        st.session_state.symptom_complexity = 'complex'  # Default to complex (requires more exchanges)


# Language configuration
LANGUAGE_CONFIG = {
    'English': {
        'code': 'en',
        'speech_recognition': 'en-US',
        'tts_code': 'en',
        'name': 'English',
        'display_name': 'English'
    },
    'Urdu': {
        'code': 'ur',
        'speech_recognition': 'ur-PK',
        'tts_code': 'ur',
        'name': 'Urdu',
        'display_name': 'اردو'
    }
}

# Voice Setup Functions
@st.cache_resource
def setup_voice_components():
    """Initialize speech recognizer only, as gTTS is now used for TTS"""
    try:
        # Initialize speech recognizer
        recognizer = sr.Recognizer()
        recognizer.energy_threshold = 290
        recognizer.dynamic_energy_threshold = True
        recognizer.pause_threshold = 1.6
         
        return recognizer
    except Exception as e:
        st.error(f"Error setting up voice components: {str(e)}")
        return None

def _format_age_display(value: int, unit: str) -> str:
    unit_l = unit.lower()
    singular = unit_l[:-1] if int(value) == 1 and unit_l.endswith("s") else unit_l
    return f"{int(value)} {singular}"

def get_age_display() -> str:
    """Back-compatible: if new fields exist use them, else fall back to old 'age' as years."""
    pd = st.session_state.patient_data or {}
    if "age_display" in pd:
        return pd["age_display"]
    if "age" in pd and pd["age"] not in (None, ""):
        return f"{pd['age']} years"
    return "N/A"

def speak_text_openai_tts(text, language='English'):
    """Use OpenAI TTS for better quality multilingual speech"""
    try:
        if not st.session_state.openai_client:
            st.error("OpenAI client not available for TTS")
            return
            
        # Use OpenAI TTS with proper streaming
        with st.session_state.openai_client.audio.speech.with_streaming_response.create(
            model="tts-1",
            voice="alloy",  # Works well for both English and Urdu
            input=text,
            speed=0.88  # Slightly slower for better comprehension
        ) as response:
            # Save and play audio
            audio_file = "temp_speech.mp3"
            response.stream_to_file(audio_file)
        
        # Play audio using pyttsx3 fallback or direct file play
        def _play_audio():
            try:
                pygame.mixer.init()
                pygame.mixer.music.load(audio_file)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)
                pygame.mixer.quit()
            except:
                # Fallback to pyttsx3
                engine = pyttsx3.init()
                engine.say(text)
                engine.runAndWait()
            finally:
                if os.path.exists(audio_file):
                    try:
                        os.remove(audio_file)
                    except:
                        pass
        
        threading.Thread(target=_play_audio, daemon=True).start()
        
    except Exception as e:
        st.error(f"TTS Error: {str(e)}")
        # Fallback to gTTS
        speak_text_gtts_fallback(text, language)
        
        
def speak_text_gtts_fallback(text, language='English'):
    """Fallback TTS using gTTS"""
    def _speak():
        try:
            lang_code = LANGUAGE_CONFIG[language]['tts_code']
            tts = gTTS(text=text, lang=lang_code, slow=False)
            audio_file = "temp_gtts.mp3"
            tts.save(audio_file)
            
            # Play the audio file
            os.system(f"start {audio_file}" if os.name == 'nt' else f"afplay {audio_file}" if os.name == 'posix' else f"mpg123 {audio_file}")
            time.sleep(len(text) * 0.1 + 2)  # Estimate playback time
            
            if os.path.exists(audio_file):
                os.remove(audio_file)
        except Exception as e:
            st.error(f"gTTS Error: {str(e)}")

    threading.Thread(target=_speak, daemon=True).start()

def listen_for_speech_openai(recognizer, language='English', timeout=10):
    """Use OpenAI Whisper for speech recognition"""
    try:
        if not st.session_state.openai_client:
            return "OpenAI client not available"
            
        with sr.Microphone() as source:
            # Adjust for ambient noise
            recognizer.adjust_for_ambient_noise(source, duration=1.0)
            
            # Listen for speech
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=55)
            
            # Convert audio to file for Whisper
            audio_data = io.BytesIO(audio.get_wav_data())
            audio_data.name = "audio.wav"
            
            # Use OpenAI Whisper
            transcript = st.session_state.openai_client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_data,
                language=LANGUAGE_CONFIG[language]['code']
            )
            
            return transcript.text
            
    except sr.WaitTimeoutError:
        return "TIMEOUT"
    except Exception as e:
        # Fallback to Google Speech Recognition
        return listen_for_speech_fallback(recognizer, language, timeout)

def listen_for_speech_fallback(recognizer, language='English', timeout=10):
    """Fallback speech recognition using Google"""
    try:
        with sr.Microphone() as source:
            recognizer.adjust_for_ambient_noise(source, duration=1.0)
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=55)
            
            # Use Google Speech Recognition with language
            lang_code = LANGUAGE_CONFIG[language]['speech_recognition']
            text = recognizer.recognize_google(audio, language=lang_code)
            return text
            
    except sr.WaitTimeoutError:
        return "TIMEOUT"
    except sr.UnknownValueError:
        if language == 'Urdu':
            return "آپ کی آواز سمجھ نہیں آئی۔ دوبارہ کوشش کریں۔"
        return "Could not understand the speech. Please try again."
    except sr.RequestError as e:
        return f"Error with speech recognition service: {str(e)}"
    except Exception as e:
        return f"Unexpected error: {str(e)}"

# Assessment Language Selection Component (now shown at patient info)
def assessment_language_selector():
    st.markdown('<div class="language-selector">', unsafe_allow_html=True)
    st.markdown("### 🌐 Assessment Language Selection / تشخیص کی زبان")
    
    col1, col2 = st.columns(2)
    with col1:
        selected_lang = st.selectbox(
            "Choose Assessment Language:",
            options=list(LANGUAGE_CONFIG.keys()),
            index=0 if st.session_state.assessment_language == 'English' else 1,
            key="assessment_language_select"
        )
    
    with col2:
        st.markdown("**Current Assessment Language:**")
        if selected_lang == 'Urdu':
            st.markdown('<span class="language-indicator urdu-lang">اردو</span>', unsafe_allow_html=True)
        else:
            st.markdown('<span class="language-indicator">English</span>', unsafe_allow_html=True)
    
    if selected_lang != st.session_state.assessment_language:
        st.session_state.assessment_language = selected_lang
        st.rerun()
    
    st.markdown('</div>', unsafe_allow_html=True)

# Hardcoding OpenAI API key
def setup_openai():
    st.session_state.openai_api_key = "your openAI API key"
    if 'openai_client' not in st.session_state:
        st.session_state.openai_client = OpenAI(api_key=st.session_state.openai_api_key)

    with st.sidebar:
        
        # Language Settings - show at all times
        st.markdown("### 🌐 Assessment Language Settings")
        current_lang = st.session_state.assessment_language
        if current_lang == 'Urdu':
            st.success("🇵🇰 Assessment: اردو (Urdu)")
        else:
            st.success("🇺🇸 Assessment: English")
                
        st.markdown("---")
        st.markdown("### 📋 System Status")
        st.info(f"**Current Step:** {st.session_state.current_step.replace('_', ' ').title()}")
        if st.session_state.voice_enabled and st.session_state.current_step == 'assessment':
            if st.session_state.is_speaking:
                st.markdown("🔊 **Status:** Speaking...")
            elif st.session_state.is_listening:
                st.markdown("🎙️ **Status:** Listening...")
            else:
                st.markdown("⏸️ **Status:** Ready")
        if st.button("🔄 Reset System"):
            for key in list(st.session_state.keys()):
                if key not in ['openai_api_key', 'openai_client']:
                    del st.session_state[key]
            initialize_session_state()
            st.rerun()

# Step indicator
def show_step_indicator():
    steps = ['Patient Info', 'Vitals', 'Assessment', 'Medical Note']
        
    current_step_map = {
        'patient_info': 0,
        'vitals': 1, 
        'assessment': 2,
        'medical_note': 3
    }
    
    current_index = current_step_map.get(st.session_state.current_step, 0)
    
    step_html = '<div class="step-indicator">'
    for i, step in enumerate(steps):
        if i < current_index:
            step_class = "step step-completed"
        elif i == current_index:
            step_class = "step step-active"
        else:
            step_class = "step step-pending"
        
        step_html += f'<div class="{step_class}">{step}</div>'
    
    step_html += '</div>'
    st.markdown(step_html, unsafe_allow_html=True)

# Patient Information Collection (English only)
def collect_patient_info():
    # Assessment language selector at the top
    assessment_language_selector()
    
    st.markdown('<div class="vitals-container">', unsafe_allow_html=True)
    st.markdown("### 👤 Patient Information")
    
    col1, col2 = st.columns(2)
    
    with col1:
        name = st.text_input("Full Name", key="patient_name")
        age_unit_english = st.selectbox("Age Unit", ["Years", "Months", "Days"], index=0, key="patient_age_unit")
            
        max_age = 120 if age_unit_english == "Years" else (120 if age_unit_english == "Months" else 365)
        age_value = st.number_input("Age", min_value=0, max_value=max_age, value=0, step=1, key="patient_age_value")    
    
    with col2:
        gender = st.selectbox("Gender", ["", "Male", "Female", "Other"], key="patient_gender")
        contact = st.text_input("Contact Number (Optional)", key="patient_contact")
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    button_text = "➡️ Continue to Vitals"
    error_text = "Please fill in all required fields (Name, Age, Gender)"
    
    if st.button(button_text, type="primary"):
        if name and gender and age_unit_english is not None:
            st.session_state.patient_data = {
                'name': name,
                'age_value': int(age_value),
                'age_unit': age_unit_english,
                'age_display': _format_age_display(age_value, age_unit_english),
                'gender': gender,
                'contact': contact,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            st.session_state.current_step = 'vitals'
            st.rerun()
        else:
            st.error(error_text)

# Vitals Collection (English only)
def collect_vitals():
    st.markdown('<div class="vitals-container">', unsafe_allow_html=True)
    patient_name = st.session_state.patient_data.get('name', 'Patient')
    st.markdown(f"### 🩺 Vital Signs for {patient_name}")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Primary Vitals")
        fever = st.number_input("🌡️ Temperature (°F)", min_value=90.0, max_value=110.0, 
                               value=98.6, step=0.1, key="fever")
        bp_systolic = st.number_input("💓 Systolic BP (mmHg)", min_value=70, max_value=200, 
                                    value=120, key="bp_sys")
        bp_diastolic = st.number_input("💓 Diastolic BP (mmHg)", min_value=40, max_value=120, 
                                     value=80, key="bp_dia")
        pulse = st.number_input("❤️ Pulse (BPM)", min_value=40, max_value=200, 
                              value=72, key="pulse")
    
    with col2:
        st.markdown("#### Additional Measurements")
        sugar_level = st.number_input("🩸 Blood Sugar (mg/dL) - Optional", 
                                    min_value=50, max_value=400, value=90, key="sugar")
        respiratory_rate = st.number_input("🫁 Respiratory Rate (per min) - Optional", 
                                         min_value=10, max_value=40, value=16, key="resp_rate")
        oxygen_saturation = st.number_input("🫀 Oxygen Saturation (%) - Optional", 
                                          min_value=80, max_value=100, value=98, key="o2_sat")
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Vital signs interpretation
    st.markdown("#### 📊 Vital Signs Assessment")
    button_text = "➡️ Start Symptom Assessment"
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if fever > 100.4:
            st.error(f"🌡️ **Fever Detected**: {fever}°F")
        elif fever < 97.0:
            st.warning(f"🌡️ **Low Temperature**: {fever}°F")
        else:
            st.success(f"🌡️ **Normal**: {fever}°F")
    
    with col2:
        if bp_systolic > 140 or bp_diastolic > 90:
            st.error(f"💓 **High BP**: {bp_systolic}/{bp_diastolic}")
        elif bp_systolic < 90 or bp_diastolic < 60:
            st.warning(f"💓 **Low BP**: {bp_systolic}/{bp_diastolic}")
        else:
            st.success(f"💓 **Normal BP**: {bp_systolic}/{bp_diastolic}")
    
    with col3:
        if pulse > 100:
            st.warning(f"❤️ **High Pulse**: {pulse} BPM")
        elif pulse < 60:
            st.warning(f"❤️ **Low Pulse**: {pulse} BPM")
        else:
            st.success(f"❤️ **Normal**: {pulse} BPM")
    
    if st.button(button_text, type="primary"):
        st.session_state.vitals = {
            'temperature': fever,
            'blood_pressure': f"{bp_systolic}/{bp_diastolic}",
            'pulse': pulse,
            'blood_sugar': sugar_level,
            'respiratory_rate': respiratory_rate,
            'oxygen_saturation': oxygen_saturation
        }
        st.session_state.current_step = 'assessment'
        initialize_assessment()
        st.rerun()

# Initialize AI Assessment
def initialize_assessment():
    if not st.session_state.openai_client:
        st.error("Please configure your OpenAI API key in the sidebar")
        return
    
    try:
        assessment_lang = st.session_state.assessment_language
        
        if assessment_lang == 'Urdu':
            system_prompt = f"""آپ ایک ڈاکٹر کے مددگار ہیں، اور آپ کا کام صرف یہ ہے کہ مریض کی پوری بیماری اور صحت سے جڑی تفصیل پہلے سے اکٹھی کریں تاکہ ڈاکٹر کو آسانی ہو۔

مریض کی معلومات:
- نام: {st.session_state.patient_data['name']}
- عمر: {get_age_display()}
- جنس: {st.session_state.patient_data['gender']}

حیاتی علامات:
- درجہ حرارت: {st.session_state.vitals['temperature']}°F
- بلڈ پریشر: {st.session_state.vitals['blood_pressure']} mmHg
- نبض: {st.session_state.vitals['pulse']} BPM

ہدایات:
1. اپنا ذاتی نام نہیں بتائیں۔
2. آواز کی بات چیت کے لیے موزوں، گرم اور پیشہ ورانہ لہجے میں بولیں
3. **انتہائی اہم**: ایک وقت میں صرف ایک یا زیادہ سے زیادہ دو سوال پوچھیں۔ لمبے جوابات نہ دیں۔
4. مختصر اور واضح سوالات کریں - زیادہ سے زیادہ 2 جملے میں
5. اچھے جواب کی مثال: "سمجھ گیا۔ بخار کب شروع ہوا؟"
6. برے جواب کی مثال: "افسوس ہے۔ مزید بتائیں؟ کب شروع ہوا؟ کیا کھانسی یا گلے میں درد بھی ہے؟"
7. ان کی بنیادی شکایت کے بارے میں پوچھ کر شروع کریں
8. مدت، شدت، محرکات، پچھلی طبی تاریخ یا متعلقہ پس منظر کے بارے میں ایک ایک کر کے پوچھیں
9. ہمدرد اور معاون بنیں، ایک دیکھ بھال کرنے والی نرس یا جونیئر ڈاکٹر کی طرح
10. کم از کم 13-15 معنی خیز بات چیت کے تبادلے ہونے تک تشخیص ختم نہ کریں۔
   صرف اس کے بعد "ASSESSMENT_COMPLETE" کے ساتھ ختم کریں۔

اب اردو میں خوش آمدیدی سلام کے ساتھ آواز کا تشخیص شروع کریں۔"""
        else:
            system_prompt = f"""You are a doctor's assistant whose ONLY role is to collect a detailed medical history for the doctor.

Patient Information:
- Name: {st.session_state.patient_data['name']}
- Age: {get_age_display()}
- Gender: {st.session_state.patient_data['gender']}

Vital Signs:
- Temperature: {st.session_state.vitals['temperature']}°F
- Blood Pressure: {st.session_state.vitals['blood_pressure']} mmHg
- Pulse: {st.session_state.vitals['pulse']} BPM

Instructions:
1. Do NOT introduce yourself with a personal name.
2. Speak in a warm, professional tone suitable for voice interaction
3. **CRITICAL**: Ask ONLY one question at a time, maximum 2 questions. Keep responses SHORT - maximum 2-3 sentences.
4. Each question should be brief and clear - no long explanations or multiple questions bundled together
5. Example of GOOD response: "I understand. When did your fever start?"
6. Example of BAD response: "I'm sorry to hear that. Can you tell me more? When did it start? Have you had any other symptoms like cough or sore throat?"
7. Start by asking about their main complaint
8. Follow up with specific related questions about duration, severity, triggers, Past medical history or relevant background - ask them ONE at a time
9. Be empathetic and supportive, like a caring nurse or junior doctor
10. Do NOT end the assessment until at least 13-15 meaningful back-and-forth exchanges have occurred. 
   Only then conclude with "ASSESSMENT_COMPLETE".

Begin the voice assessment now with a welcoming greeting."""


        response = st.session_state.openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "system", "content": system_prompt}],
            max_tokens=100,
            temperature=0.7
        )

        # Get AI's generated text but don't show it yet
        ai_first_response = response.choices[0].message.content

        # 🎯 Force greeting as first visible message
        if assessment_lang == 'Urdu':
            initial_message = f"السلام علیکم {st.session_state.patient_data['name']}! میں آپ کی کیسے مدد کر سکتا ہوں؟"
        else:
            initial_message = f"Hello {st.session_state.patient_data['name']}! What brings you to our clinic today?"

        st.session_state.conversation = [{"role": "assistant", "content": initial_message, "language": assessment_lang}]
        
        # Store the message to be spoken
        st.session_state.pending_speech = initial_message
        st.session_state.pending_speech_language = assessment_lang
        
        st.session_state.ai_buffer = ai_first_response
        
    except Exception as e:
        st.error(f"Error initializing assessment: {str(e)}")
        assessment_lang = st.session_state.assessment_language
        if assessment_lang == 'Urdu':
            initial_msg = f"السلام علیکم {st.session_state.patient_data['name']}! میں آپ کی کیسے مدد کر سکتا ہوں؟"
        else:
            initial_msg = f"Hello {st.session_state.patient_data['name']}! What brings you to the clinic today?"
        
        st.session_state.conversation = [{"role": "assistant", "content": initial_msg, "language": assessment_lang}]
        st.session_state.pending_speech = initial_msg
        st.session_state.pending_speech_language = assessment_lang

# Voice Controls Component
def voice_controls():
    if not st.session_state.voice_enabled:
        return None
    
    st.markdown('<div class="voice-controls">', unsafe_allow_html=True)
    st.markdown("### 🎤 Voice Interaction Controls")
    
    # Show speaking indicator
    if st.session_state.is_speaking:
        st.markdown('<div class="speaking-indicator">🔊 AI is speaking...</div>', unsafe_allow_html=True)
    
    # Show listening indicator
    if st.session_state.is_listening:
        st.markdown('<div class="listening-indicator">🎙️ LISTENING - Please speak now</div>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([2, 2, 1])
    
    with col1:
        if not st.session_state.is_speaking and not st.session_state.is_listening:
            button_text = "🎙️ Start Voice Response"
            
            if st.button(button_text, type="primary", key="start_listening"):
                return "START_LISTENING"
        else:
            st.button("🎙️ Start Voice Response", disabled=True, key="start_listening_disabled")
    
    with col2:
        button_text = "🔊 Repeat Question"
        
        if st.button(button_text, key="repeat_question"):
            return "REPEAT_QUESTION"
    
    with col3:
        button_text = "⏹️ Stop"
        
        if st.button(button_text, key="stop_voice"):
            return "STOP_VOICE"
    
    # Auto-play first message
    if st.session_state.pending_speech and st.session_state.voice_enabled:
        st.info("🔊 The AI will now speak the question...")
        
        speak_text_openai_tts(st.session_state.pending_speech, st.session_state.pending_speech_language)
        st.session_state.pending_speech = None
        st.session_state.pending_speech_language = None
    
    st.markdown("**Instructions:** Click 'Start Voice Response' and speak clearly when prompted.")
        
    st.markdown('</div>', unsafe_allow_html=True)
    
    return None

# Symptom Assessment Chat with Voice
def conduct_assessment():
    patient_name = st.session_state.patient_data['name']
    
    st.markdown(f"### 🤖 Voice Symptom Assessment for {patient_name}")
    
    # Display conversation
    chat_container = st.container()
    
    with chat_container:
        for i, message in enumerate(st.session_state.conversation):
            msg_lang = message.get("language", "English")
            
            if message["role"] == "assistant":
                clean_content = message["content"].replace("ASSESSMENT_COMPLETE", "")
                if msg_lang == 'Urdu':
                    st.markdown(f'<div class="chat-message assistant-message"><span class="language-indicator urdu-lang">اردو</span><br>🤖 <strong>AI اسسٹنٹ:</strong><br><span class="urdu-text">{clean_content}</span></div>', 
                               unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="chat-message assistant-message"><span class="language-indicator">English</span><br>🤖 <strong>AI Assistant:</strong><br>{clean_content}</div>', 
                               unsafe_allow_html=True)
            else:
                if msg_lang == 'Urdu':
                    st.markdown(f'<div class="chat-message user-message"><span class="language-indicator urdu-lang">اردو</span><br>👤 <strong>مریض:</strong><br><span class="urdu-text">{message["content"]}</span></div>', 
                               unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="chat-message user-message"><span class="language-indicator">English</span><br>👤 <strong>Patient:</strong><br>{message["content"]}</div>', 
                               unsafe_allow_html=True)
    
    # Voice controls
    voice_action = voice_controls()
    
    # Handle voice actions
    if voice_action == "START_LISTENING":
        handle_voice_input()
    elif voice_action == "REPEAT_QUESTION":
        repeat_last_question()
    elif voice_action == "STOP_VOICE":
        st.session_state.is_listening = False
        st.session_state.is_speaking = False
    
    # Check if assessment is complete
    if st.session_state.assessment_complete:
        st.success("🎉 Assessment completed! Ready to generate medical note.")
        button_text = "📋 Generate Medical Note"
        
        if st.button(button_text, type="primary"):
            generate_medical_note()
            st.session_state.current_step = 'medical_note'
            st.rerun()
    else:
        # Text input fallback
        st.markdown("---")
        st.markdown("### ⌨️ Text Input (Alternative)")
        placeholder_text = "Or type your response here:"
        button_text = "Send Text Response"
        emergency_text = "⏭️ Complete Assessment"
        
        with st.form("patient_response_form"):
            patient_input = st.text_area(placeholder_text, height=80)
            submitted = st.form_submit_button(button_text, type="secondary")
            
            if submitted and patient_input.strip():
                send_patient_response(patient_input)
                st.rerun()
        
        # Emergency skip
        if st.button(emergency_text, type="secondary"):
            st.session_state.assessment_complete = True
            generate_medical_note()
            st.session_state.current_step = 'medical_note'
            st.rerun()

def handle_voice_input():
    """Handle voice input from patient"""
    if not st.session_state.speech_recognizer:
        st.error("Speech recognition not available. Please use text input.")
        return
    
    st.session_state.is_listening = True
    
    # Show listening indicator and get speech
    spinner_text = "🎙️ Listening... Please speak now"
    
    with st.spinner(spinner_text):
        # Listen for speech using OpenAI Whisper
        speech_text = listen_for_speech_openai(
            st.session_state.speech_recognizer, 
            st.session_state.assessment_language, 
            timeout=15
        )
        
        st.session_state.is_listening = False
        
        if speech_text == "TIMEOUT":
            st.warning("⏰ No speech detected. Please try again.")
        elif "Error" in speech_text or "Could not understand" in speech_text or "سمجھ نہیں آئی" in speech_text:
            st.error(f"❌ {speech_text}")
        else:
            st.success(f"✅ Heard: {speech_text}")
            send_patient_response(speech_text)
            # Force page refresh to show new message
            time.sleep(1)
            st.rerun()

def repeat_last_question():
    """Repeat the last AI question via voice"""
    if st.session_state.conversation and st.session_state.voice_enabled:
        last_ai_message = None
        last_ai_language = "English"
        
        for message in reversed(st.session_state.conversation):
            if message["role"] == "assistant":
                last_ai_message = message["content"]
                last_ai_language = message.get("language", "English")
                break
        
        if last_ai_message:
            st.info("🔊 Repeating last question...")
            
            speak_text_openai_tts(
                last_ai_message.replace("ASSESSMENT_COMPLETE", ""), 
                last_ai_language
            )
        else:
            st.warning("No previous question to repeat.")

def reset_appointment_states():
    """Reset all appointment-related session states"""
    st.session_state.waiting_for_appointment_response = False
    st.session_state.waiting_for_appointment_selection = False
    st.session_state.appointment_date_time_collected = False
    st.session_state.patient_preferred_date = None
    st.session_state.patient_preferred_time = None
    st.session_state.appointment_recommendations = None
    # Complete corrected send_patient_response function with all fixes:

def assess_symptom_complexity(conversation_history):
    """Determine if symptoms are simple or complex using AI"""
    if not st.session_state.openai_client:
        return "complex"  # Default to complex if AI unavailable
    
    try:
        # Extract first few patient responses
        patient_responses = [
            msg['content'] for msg in conversation_history 
            if msg['role'] == 'user'
        ][:3]  # First 3 patient responses
        
        responses_text = "\n".join(patient_responses)
        
        current_lang = st.session_state.assessment_language
        
        if current_lang == 'Urdu':
            prompt = f"""مریض کی علامات کا جائزہ لیں اور بتائیں کہ یہ آسان ہیں یا پیچیدہ:

مریض کے جوابات:
{responses_text}

اگر علامات عام زندگی کی بیماریاں ہیں (مثلاً: سردی، کھانسی، بخار، سر درد، معمولی پیٹ کی تکلیف) تو "simple" لکھیں۔
اگر علامات سنگین یا پیچیدہ ہیں (مثلاً: شدید درد، پرانی بیماریاں، مستقل مسائل) تو "complex" لکھیں۔

صرف ایک لفظ میں جواب دیں: simple یا complex"""
        else:
            prompt = f"""Assess the patient's symptoms and determine if they are simple or complex:

Patient's responses:
{responses_text}

If symptoms are common daily life issues (like: cold, cough, fever, headache, minor stomach upset, flu-like symptoms) respond with "simple".
If symptoms are serious or complex (like: severe pain, chronic conditions, persistent problems, multiple symptoms) respond with "complex".

Respond with only ONE word: simple or complex"""
        
        response = st.session_state.openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=10,
            temperature=0.3
        )
        
        result = response.choices[0].message.content.strip().lower()
        return "simple" if "simple" in result else "complex"
        
    except Exception as e:
        return "complex"  # Default to complex on error


def send_patient_response(patient_input):
    """Enhanced version with dynamic complexity assessment"""
    if not st.session_state.openai_client:
        st.error("Please configure your OpenAI API key")
        return
    
    current_lang = st.session_state.assessment_language
    
    # Add patient's response to conversation
    st.session_state.conversation.append({
        "role": "user", 
        "content": patient_input, 
        "language": current_lang
    })
    
    # Assess complexity after first 2-3 patient responses
    if not st.session_state.complexity_assessed and len([m for m in st.session_state.conversation if m['role'] == 'user']) >= 2:
        st.session_state.symptom_complexity = assess_symptom_complexity(st.session_state.conversation)
        st.session_state.complexity_assessed = True
        
        # Show complexity indicator
        if st.session_state.symptom_complexity == "simple":
            st.info("ℹ️ Simple symptoms detected - Quick assessment mode")
        else:
            st.info("ℹ️ Complex symptoms detected - Detailed assessment mode")
    
    # Handle appointment response (yes/no to booking)
    if st.session_state.waiting_for_appointment_response:
        handle_appointment_response(patient_input)
        return
    
    # Handle appointment date/time collection
    if st.session_state.waiting_for_appointment_selection and not st.session_state.appointment_date_time_collected:
        # Check if user wants to cancel
        cancel_keywords_en = ['cancel', 'skip', 'no', 'not now', 'later', 'nevermind']
        cancel_keywords_ur = ['منسوخ', 'چھوڑ', 'نہیں', 'بعد میں']
        
        if any(word in patient_input.lower() for word in cancel_keywords_en) or \
           any(word in patient_input for word in cancel_keywords_ur):
            if current_lang == 'Urdu':
                response = "ٹھیک ہے، اپائنٹمنٹ منسوخ کر دی گئی۔ ASSESSMENT_COMPLETE"
            else:
                response = "Okay, appointment booking cancelled. ASSESSMENT_COMPLETE"
            
            st.session_state.conversation.append({
                "role": "assistant",
                "content": response,
                "language": current_lang
            })
            
            if st.session_state.voice_enabled:
                speak_text_openai_tts(response.replace("ASSESSMENT_COMPLETE", ""), current_lang)
            
            reset_appointment_states()
            st.session_state.assessment_complete = True
            return
        
        # Parse date and time preference
        date_time_pref = parse_date_time_preference(patient_input)
        
        st.session_state.patient_preferred_date = date_time_pref['date']
        st.session_state.patient_preferred_time = date_time_pref['time']
        st.session_state.appointment_date_time_collected = True
        
        # Generate recommendations based on preference
        with st.spinner("Finding doctors..."):
            recommendations = generate_appointment_recommendations(
                date_time_pref['date'], 
                date_time_pref['time']
            )
            st.session_state.appointment_recommendations = recommendations
        
        # SHORT presentation of doctors
        if current_lang == 'Urdu':
            response = f"""**{date_time_pref['date']}** کو **{date_time_pref['time']}** بجے دستیاب ڈاکٹر:
{format_recommendations_text(recommendations, 'Urdu')}

اپنا انتخاب بتائیں (1، 2، یا 3)۔"""
        else:
            response = f"""Available doctors for **{date_time_pref['date']}** at **{date_time_pref['time']}**:
{format_recommendations_text(recommendations, 'English')}

Please select (1, 2, or 3)."""
        
        st.session_state.conversation.append({
            "role": "assistant",
            "content": response,
            "language": current_lang
        })
        
        if st.session_state.voice_enabled:
            speak_text_openai_tts(response, current_lang)
        
        return
    
    # Handle final doctor selection
    if st.session_state.waiting_for_appointment_selection and st.session_state.appointment_date_time_collected:
        cancel_keywords_en = ['cancel', 'skip', 'no', 'not now', 'later', 'nevermind']
        cancel_keywords_ur = ['منسوخ', 'چھوڑ', 'نہیں', 'بعد میں']
        
        if any(word in patient_input.lower() for word in cancel_keywords_en) or \
           any(word in patient_input for word in cancel_keywords_ur):
            if current_lang == 'Urdu':
                response = "ٹھیک ہے، اپائنٹمنٹ منسوخ کر دی گئی۔ ASSESSMENT_COMPLETE"
            else:
                response = "Okay, appointment booking cancelled. ASSESSMENT_COMPLETE"
            
            st.session_state.conversation.append({
                "role": "assistant",
                "content": response,
                "language": current_lang
            })
            
            if st.session_state.voice_enabled:
                speak_text_openai_tts(response.replace("ASSESSMENT_COMPLETE", ""), current_lang)
            
            reset_appointment_states()
            st.session_state.assessment_complete = True
            return
        
        appointment_details = parse_appointment_selection(
            patient_input, 
            st.session_state.appointment_recommendations
        )
        
        if appointment_details:
            # Appointment successfully booked
            st.session_state.appointment_booked = True
            st.session_state.appointment_details = appointment_details
            st.session_state.waiting_for_appointment_selection = False
            
            if current_lang == 'Urdu':
                confirmation = f"""✅ اپائنٹمنٹ بک ہو گئی!

ڈاکٹر: {appointment_details['doctor_name']}
تاریخ: {appointment_details['selected_date']}
وقت: {appointment_details['selected_time']}

وقت پر پہنچیں۔ ASSESSMENT_COMPLETE"""
            else:
                confirmation = f"""✅ Appointment Confirmed!

Doctor: {appointment_details['doctor_name']}
Date: {appointment_details['selected_date']}
Time: {appointment_details['selected_time']}

Please arrive on time. ASSESSMENT_COMPLETE"""
            
            st.session_state.conversation.append({
                "role": "assistant",
                "content": confirmation,
                "language": current_lang
            })
            
            if st.session_state.voice_enabled:
                speak_text_openai_tts(confirmation.replace("ASSESSMENT_COMPLETE", ""), current_lang)
            
            st.session_state.assessment_complete = True
            
            if not st.session_state.medical_note:
                generate_medical_note()
            
            updated_note = update_medical_note_with_appointment(appointment_details)
            st.session_state.medical_note = updated_note
            
            return
        else:
            if current_lang == 'Urdu':
                clarification = "معذرت، میں آپ کا انتخاب سمجھ نہیں سکا۔ براہ کرم ڈاکٹر کا نمبر (1، 2، یا 3) بتائیں۔\nیا منسوخ کہیں اگر آپ اپائنٹمنٹ نہیں چاہتے۔"
            else:
                clarification = "I'm sorry, I couldn't understand your selection. Please tell me the doctor number (1, 2, or 3).\nOr say 'cancel' if you don't want to book."
            
            st.session_state.conversation.append({
                "role": "assistant",
                "content": clarification,
                "language": current_lang
            })
            
            if st.session_state.voice_enabled:
                speak_text_openai_tts(clarification, current_lang)
            
            return
    
    # Regular assessment with dynamic complexity
    try:
        # Determine number of exchanges needed based on complexity
        user_messages_count = len([m for m in st.session_state.conversation if m['role'] == 'user'])
        
        if st.session_state.symptom_complexity == "simple":
            min_exchanges = 5  # Simple: 5-6 exchanges
        else:
            min_exchanges = 13  # Complex: 13-15 exchanges
        
        if current_lang == 'Urdu':
            if st.session_state.symptom_complexity == "simple":
                system_content = f"""اردو میں آسان علامات کا جائزہ جاری رکھیں۔ مریض کی علامات عام ہیں (جیسے سردی، کھانسی، بخار)۔

مریض: {st.session_state.patient_data['name']}, {get_age_display()}
حالیہ حیاتی علامات: درجہ حرارت: {st.session_state.vitals['temperature']}°F, بی پی: {st.session_state.vitals['blood_pressure']}, نبض: {st.session_state.vitals['pulse']} BPM

آسان علامات کے لیے رہنما اصول:
- **انتہائی اہم**: ایک وقت میں صرف ایک سوال پوچھیں، زیادہ سے زیادہ دو۔ مختصر جواب دیں (2-3 جملے)
- صرف بنیادی سوالات پوچھیں: علامات کی شدت، کتنے دن سے، کوئی الرجی؟ - ایک ایک کر کے
- پرانی طبی تاریخ یا خاندانی تاریخ کی ضرورت نہیں
- {user_messages_count} سوالات ہو چکے ہیں
- {min_exchanges} تبادلے کے بعد فوری طور پر یہ پوچھیں: "کیا آپ ہمارے ڈاکٹر سے اپائنٹمنٹ لینا چاہیں گے؟"

صرف اردو میں جواب دیں۔"""
            else:
                system_content = f"""اردو میں پیچیدہ علامات کا تفصیلی جائزہ جاری رکھیں۔

مریض: {st.session_state.patient_data['name']}, {get_age_display()}
حالیہ حیاتی علامات: درجہ حرارت: {st.session_state.vitals['temperature']}°F, بی پی: {st.session_state.vitals['blood_pressure']}, نبض: {st.session_state.vitals['pulse']} BPM

پیچیدہ علامات کے لیے رہنما اصول:
- **انتہائی اہم**: ایک وقت میں صرف ایک سوال پوچھیں، زیادہ سے زیادہ دو۔ مختصر جواب دیں (2-3 جملے)
- تفصیلی سوالات پوچھیں: شدت، مدت، محرکات - ایک ایک کر کے
- پرانی طبی تاریخ، موجودہ دوائیں، الرجی - ایک ایک کر کے پوچھیں
- خاندانی تاریخ، طرز زندگی کے عوامل - ایک ایک کر کے
- {user_messages_count} سوالات ہو چکے ہیں
- {min_exchanges} تبادلے کے بعد پوچھیں: "کیا آپ ہمارے ڈاکٹر سے اپائنٹمنٹ لینا چاہیں گے؟"

صرف اردو میں جواب دیں۔"""
        else:
            if st.session_state.symptom_complexity == "simple":
                system_content = f"""Continue simple symptom assessment in English. Patient has common symptoms (cold, cough, fever, flu-like).

Patient: {st.session_state.patient_data['name']}, {get_age_display()}
Current vitals: Temp: {st.session_state.vitals['temperature']}°F, BP: {st.session_state.vitals['blood_pressure']}, Pulse: {st.session_state.vitals['pulse']} BPM

Guidelines for SIMPLE symptoms:
- **CRITICAL**: Ask ONLY one question at a time, maximum 2. Keep responses SHORT (2-3 sentences max)
- Ask only basic questions: severity, duration, any allergies? - Ask them ONE at a time
- NO need for past medical history or family history
- {user_messages_count} exchanges completed
- After {min_exchanges} exchanges, immediately ask: "Would you like to schedule an appointment with one of our doctors?"

Respond only in English."""
            else:
                system_content = f"""Continue detailed symptom assessment in English. Patient has complex symptoms requiring thorough evaluation.

Patient: {st.session_state.patient_data['name']}, {get_age_display()}
Current vitals: Temp: {st.session_state.vitals['temperature']}°F, BP: {st.session_state.vitals['blood_pressure']}, Pulse: {st.session_state.vitals['pulse']} BPM

Guidelines for COMPLEX symptoms:
- **CRITICAL**: Ask ONLY one question at a time, maximum 2. Keep responses SHORT (2-3 sentences max)
- Ask detailed questions: severity, duration, triggers - Ask them ONE at a time
- Inquire about past medical history, current medications, allergies - Ask ONE at a time
- Ask about family history, lifestyle factors - Ask ONE at a time
- {user_messages_count} exchanges completed
- After {min_exchanges} exchanges, ask: "Would you like to schedule an appointment with one of our doctors?"

Respond only in English."""
        
        messages = [{"role": "system", "content": system_content}]
        
        for msg in st.session_state.conversation:
            messages.append({
                "role": msg["role"], 
                "content": msg["content"]
            })
        
        response = st.session_state.openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            max_tokens=120,
            temperature=0.7
        )
        
        ai_response = response.choices[0].message.content
        
        # Check if AI is asking about appointment
        if ("appointment" in ai_response.lower() or "اپائنٹمنٹ" in ai_response) and \
           ("?" in ai_response or "؟" in ai_response):
            st.session_state.waiting_for_appointment_response = True
        
        st.session_state.conversation.append({
            "role": "assistant", 
            "content": ai_response, 
            "language": current_lang
        })
        
        if st.session_state.voice_enabled:
            speak_text_openai_tts(ai_response.replace("ASSESSMENT_COMPLETE", ""), current_lang)
        
        if "ASSESSMENT_COMPLETE" in ai_response:
            st.session_state.assessment_complete = True

    except Exception as e:
        st.error(f"Error getting AI response: {str(e)}")
        
        if current_lang == 'Urdu':
            fallback_msg = "معذرت، مجھے آپ کا جواب پروسیس کرنے میں دشواری ہو رہی ہے۔ کیا آپ اسے دوبارہ کہہ سکتے ہیں؟"
        else:
            fallback_msg = "I apologize, but I'm having trouble processing your response. Could you please repeat that?"
        
        st.session_state.conversation.append({
            "role": "assistant", 
            "content": fallback_msg, 
            "language": current_lang
        })
        
        if st.session_state.voice_enabled:
            speak_text_openai_tts(fallback_msg, current_lang)

# Generate Medical Note (English only)
def generate_medical_note():
    if not st.session_state.openai_client:
        st.error("Please configure your OpenAI API key")
        return
    
    try:
        conversation_text = "\n".join([
            f"{msg['role']} ({msg.get('language', 'English')}): {msg['content']}" 
            for msg in st.session_state.conversation
        ])
        
        # Generate note in English for medical records
        system_prompt = f"""Generate a comprehensive medical note in English based on the multilingual patient assessment. Format it professionally for doctor review.

PATIENT INFORMATION:
- Name: {st.session_state.patient_data['name']}
- Age: {get_age_display()}
- Gender: {st.session_state.patient_data['gender']}
- Contact: {st.session_state.patient_data['contact']}
- Date/Time: {st.session_state.patient_data['timestamp']}
- Assessment Language: {st.session_state.assessment_language}

VITAL SIGNS:
- Temperature: {st.session_state.vitals['temperature']}°F
- Blood Pressure: {st.session_state.vitals['blood_pressure']} mmHg
- Pulse: {st.session_state.vitals['pulse']} BPM
- Blood Sugar: {st.session_state.vitals['blood_sugar']} mg/dL
- Respiratory Rate: {st.session_state.vitals['respiratory_rate']} per min
- Oxygen Saturation: {st.session_state.vitals['oxygen_saturation']}%

MULTILINGUAL CONVERSATION HISTORY (Voice Assessment):
{conversation_text}

Create a structured medical note with:
1. PATIENT INFORMATION
2. VITAL SIGNS
3. CHIEF COMPLAINT
4. HISTORY OF PRESENT ILLNESS
5. ASSESSMENT SUMMARY
6. POSSIBLE DIFFERENTIAL DIAGNOSES
7. RECOMMENDATIONS FOR PHYSICIAN
8. ANY URGENT CONCERNS 

IMPORTANT: When creating Possible differential diagnoses, always consider the patient's gender and age, since the same symptom may have different implications in the oppposite genders.

Note: This assessment was conducted in {st.session_state.assessment_language}. Translate key symptoms and complaints to English for medical record consistency."""

        response = st.session_state.openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "system", "content": system_prompt}],
            max_tokens=1000,
            temperature=0.3
        )
        
        st.session_state.medical_note = response.choices[0].message.content
        
    except Exception as e:
        st.error(f"Error generating medical note: {str(e)}")
        st.session_state.medical_note = f"""
MULTILINGUAL MEDICAL ASSESSMENT NOTE
===================================

PATIENT INFORMATION:
- Name: {st.session_state.patient_data['name']}
- Age: {get_age_display()}
- Gender: {st.session_state.patient_data['gender']}
- Contact: {st.session_state.patient_data['contact']}
- Date/Time: {st.session_state.patient_data['timestamp']}
- Assessment Language: {st.session_state.assessment_language}

VITAL SIGNS:
- Temperature: {st.session_state.vitals['temperature']}°F
- Blood Pressure: {st.session_state.vitals['blood_pressure']} mmHg
- Pulse: {st.session_state.vitals['pulse']} BPM

ASSESSMENT METHOD: Multilingual voice-based symptom assessment
CONVERSATION EXCHANGES: {len(st.session_state.conversation)} messages

NOTE: AI analysis unavailable. Please review multilingual voice conversation transcript.
"""


def generate_appointment_recommendations(preferred_date=None, preferred_time=None):
    """Generate concise appointment recommendations based on patient's date/time preference"""
    if not st.session_state.openai_client:
        st.error("OpenAI client not available for recommendations")
        return None
    
    try:
        # Extract key symptoms from conversation
        conversation_text = "\n".join([
            f"{msg['content']}" 
            for msg in st.session_state.conversation 
            if msg['role'] == 'user'
        ][:5])  # First 5 patient responses
        
        current_lang = st.session_state.assessment_language
        
        preference_info = f"Date: {preferred_date}, Time: {preferred_time}"
        
        if current_lang == 'Urdu':
            system_prompt = f"""مریض کی علامات کی بنیاد پر صرف متعلقہ ڈاکٹروں کی سفارش کریں۔ صرف وہ ڈاکٹر شامل کریں جن کی مخصوصیت مریض کی علامات سے میل کھاتی ہو۔

مریض کی بنیادی علامات:
{conversation_text}

مریض کی ترجیح: {preference_info}

اہم:
- بخار اور کھانسی کے لیے: عام معالج یا اندرونی امراض کے ڈاکٹر
- آنکھوں کے مسائل کے لیے: آنکھوں کا ماہر
- دل کے مسائل کے لیے: ماہرِ قلب
- بچوں کے لیے: ماہر اطفال
- جلد کے مسائل کے لیے: ماہرِ جلد
- مخصوصیت کو علامات سے بالکل میل کرنا چاہیے

JSON فارمیٹ میں (کوئی اضافی متن نہیں):
{{
  "recommendations": [
    {{
      "doctor_name": "ڈاکٹر کا نام (انگلش میں)",
      "specialization_ur": "خصوصیت",
      "specialization_en": "Specialization",
      "available_date": "{preferred_date}",
      "available_time": "{preferred_time}"
    }}
  ]
}}

صرف 3 ڈاکٹر شامل کریں جو مریض کی علامات سے متعلق ہوں۔"""
        else:
            system_prompt = f"""Recommend 3 appropriate doctors based on patient's symptoms. Choose ONLY specialists relevant to the patient's symptoms.

Patient's Main Symptoms:
{conversation_text}

Patient's Preference: {preference_info}

IMPORTANT: 
- For fever and cough: Recommend General Physician or Internal Medicine
- For eye problems: Recommend Ophthalmologist
- For heart issues: Recommend Cardiologist
- For children: Recommend Pediatrician
- For skin issues: Recommend Dermatologist
- Match the specialization EXACTLY to the symptoms

Respond in JSON format only (no extra text):
{{
  "recommendations": [
    {{
      "doctor_name": "Dr. Name",
      "specialization_ur": "اردو میں خصوصیت",
      "specialization_en": "Specialization",
      "available_date": "{preferred_date}",
      "available_time": "{preferred_time}"
    }}
  ]
}}

Include only 3 doctors with specializations that match the patient's symptoms."""

        response = st.session_state.openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "system", "content": system_prompt}],
            max_tokens=500,
            temperature=0.7
        )
        
        result = response.choices[0].message.content
        result = result.replace('```json', '').replace('```', '').strip()
        recommendations = json.loads(result)
        
        return recommendations
        
    except Exception as e:
        st.error(f"Error generating recommendations: {str(e)}")
        # Fallback with patient's preferred time
        return {
            "recommendations": [
                {
                    "doctor_name": "Dr. Ahmed Khan",
                    "specialization_ur": "عام معالج",
                    "specialization_en": "General Physician",
                    "available_date": preferred_date or "2025-11-20",
                    "available_time": preferred_time or "09:00 AM"
                },
                {
                    "doctor_name": "Dr. Sarah Ali",
                    "specialization_ur": "اندرونی امراض",
                    "specialization_en": "Internal Medicine",
                    "available_date": preferred_date or "2025-11-20",
                    "available_time": preferred_time or "10:00 AM"
                },
                {
                    "doctor_name": "Dr. Hassan Raza",
                    "specialization_ur": "خاندانی ڈاکٹر",
                    "specialization_en": "Family Medicine",
                    "available_date": preferred_date or "2025-11-20",
                    "available_time": preferred_time or "11:00 AM"
                }
            ]
        }



def ask_for_appointment_scheduling():
    """Bot asks patient if they want to schedule an appointment"""
    current_lang = st.session_state.assessment_language
    
    if current_lang == 'Urdu':
        question = "کیا آپ ہمارے کسی ڈاکٹر کے ساتھ اپائنٹمنٹ بک کرنا چاہیں گے؟"
    else:
        question = "Would you like to schedule an appointment with one of our doctors?"
    
    # Add bot's question to conversation
    st.session_state.conversation.append({
        "role": "assistant",
        "content": question,
        "language": current_lang
    })
    
    # Speak the question
    if st.session_state.voice_enabled:
        st.session_state.pending_speech = question
        st.session_state.pending_speech_language = current_lang
    
    st.session_state.waiting_for_appointment_response = True


def handle_appointment_response(patient_response):
    """Handle patient's response about appointment scheduling"""
    patient_response_lower = patient_response.lower().strip()
    current_lang = st.session_state.assessment_language
    
    # Check if response is affirmative
    affirmative_responses_en = ['yes', 'yeah', 'sure', 'okay', 'ok', 'please', 'book', 'schedule', 'appointment']
    affirmative_responses_ur = ['ہاں', 'جی', 'ٹھیک', 'کریں', 'بک']
    
    is_yes = any(word in patient_response_lower for word in affirmative_responses_en) or \
             any(word in patient_response for word in affirmative_responses_ur)
    
    if is_yes:
        # Ask for date and time preference FIRST
        if current_lang == 'Urdu':
            response = """بہت اچھا! آپ کون سی تاریخ اور وقت پسند کریں گے؟"""
        else:
            response = """Great! What date and time would you prefer?"""
        
        st.session_state.conversation.append({
            "role": "assistant",
            "content": response,
            "language": current_lang
        })
        
        if st.session_state.voice_enabled:
            speak_text_openai_tts(response, current_lang)
        
        st.session_state.waiting_for_appointment_response = False
        st.session_state.waiting_for_appointment_selection = True
        
    else:
        # Patient declined - PROPERLY RESET ALL STATES
        if current_lang == 'Urdu':
            response = "کوئی بات نہیں۔ آپ چاہیں تو بعد میں بھی اپائنٹمنٹ بک کر سکتے ہیں۔ ASSESSMENT_COMPLETE"
        else:
            response = "No problem. You can schedule an appointment later if needed. ASSESSMENT_COMPLETE"
        
        st.session_state.conversation.append({
            "role": "assistant",
            "content": response,
            "language": current_lang
        })
        
        if st.session_state.voice_enabled:
            speak_text_openai_tts(response.replace("ASSESSMENT_COMPLETE", ""), current_lang)
        
        # CRITICAL: Reset all appointment states
        reset_appointment_states()
        st.session_state.assessment_complete = True


def parse_date_time_preference(patient_response):
    """Parse patient's preferred date and time from their response"""
    from datetime import datetime, timedelta
    
    try:
        response_lower = patient_response.lower()
        current_date = datetime.now()
        
        # Parse date
        preferred_date = None
        
        # Check for relative dates
        if 'tomorrow' in response_lower or 'کل' in patient_response:
            preferred_date = (current_date + timedelta(days=1)).strftime("%Y-%m-%d")
        elif 'day after tomorrow' in response_lower or 'پرسوں' in patient_response:
            preferred_date = (current_date + timedelta(days=2)).strftime("%Y-%m-%d")
        elif 'today' in response_lower or 'آج' in patient_response:
            preferred_date = current_date.strftime("%Y-%m-%d")
        else:
            # Try to find YYYY-MM-DD format
            import re
            date_match = re.search(r'20\d{2}-\d{2}-\d{2}', patient_response)
            if date_match:
                preferred_date = date_match.group()
            else:
                # Default to next day if no date found
                preferred_date = (current_date + timedelta(days=1)).strftime("%Y-%m-%d")
        
        # Parse time
        preferred_time = None
        import re
        
        # First, check for explicit AM/PM format (e.g., "8pm", "8 pm", "8:00pm", "8pm tomorrow")
        pm_match = re.search(r'(\d{1,2})\s*:?\s*(\d{0,2})\s*(pm|p\.m\.)', response_lower)
        am_match = re.search(r'(\d{1,2})\s*:?\s*(\d{0,2})\s*(am|a\.m\.)', response_lower)
        
        # Also check if "pm" or "am" appears directly after a number (fallback pattern)
        if not pm_match:
            pm_check = re.search(r'(\d{1,2})\s*(pm|p\.m\.)', response_lower)
            if pm_check:
                pm_match = pm_check
        if not am_match:
            am_check = re.search(r'(\d{1,2})\s*(am|a\.m\.)', response_lower)
            if am_check:
                am_match = am_check
        
        if pm_match:
            hour = int(pm_match.group(1))
            # Handle minutes if present (group 2 might not exist in fallback pattern)
            try:
                minute_str = pm_match.group(2)
                minute = int(minute_str) if minute_str else 0
            except (IndexError, ValueError):
                minute = 0
            # Handle 12 PM (noon) - stay as 12
            if hour == 12:
                formatted_hour = 12
            # Handle 1-11 PM - keep as is (they're already in correct range)
            elif hour < 12:
                formatted_hour = hour
            # Handle hours 13-23 should not happen in PM notation, but just in case
            else:
                formatted_hour = hour
            preferred_time = f'{formatted_hour:02d}:{minute:02d} PM'
        elif am_match:
            hour = int(am_match.group(1))
            # Handle minutes if present (group 2 might not exist in fallback pattern)
            try:
                minute_str = am_match.group(2)
                minute = int(minute_str) if minute_str else 0
            except (IndexError, ValueError):
                minute = 0
            if hour == 12:
                hour = 0
            preferred_time = f'{hour:02d}:{minute:02d} AM'
        else:
            # Check for time keywords
            time_keywords = {
                'morning': '09:00 AM',
                'afternoon': '02:00 PM',
                'evening': '06:00 PM',
                'night': '08:00 PM',
                'صبح': '09:00 AM',
                'دوپہر': '02:00 PM',
                'شام': '06:00 PM',
                'رات': '08:00 PM'
            }
            
            for keyword, time_val in time_keywords.items():
                if keyword in response_lower or keyword in patient_response:
                    preferred_time = time_val
                    break
            
            # If no keyword match, try to extract just hour number (assume PM for evening hours)
            if not preferred_time:
                hour_match = re.search(r'\b(\d{1,2})\b', patient_response)
                if hour_match:
                    hour = int(hour_match.group(1))
                    # Assume PM for hours after noon (1-11), AM for morning (1-11)
                    # If ambiguous, default to PM for evening context
                    if hour <= 11:
                        # Check context - if "evening", "night", "pm" mentioned anywhere, use PM
                        if any(word in response_lower for word in ['evening', 'night', 'pm', 'شام', 'رات']):
                            preferred_time = f'{hour:02d}:00 PM'
                        else:
                            preferred_time = f'{hour:02d}:00 AM'
                    else:
                        preferred_time = f'{hour:02d}:00 PM'
            
            # Default to morning if nothing specified
            if not preferred_time:
                preferred_time = '09:00 AM'
        
        return {
            'date': preferred_date,
            'time': preferred_time,
            'date_range': [preferred_date, 
                          (datetime.strptime(preferred_date, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d"),
                          (datetime.strptime(preferred_date, "%Y-%m-%d") + timedelta(days=2)).strftime("%Y-%m-%d")]
        }
        
    except Exception as e:
        # Fallback to default
        return {
            'date': (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"),
            'time': '09:00 AM',
            'date_range': [(datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(1, 4)]
        }

def format_recommendations_text(recommendations, language):
    """Format appointment recommendations as SHORT, concise text"""
    if not recommendations or 'recommendations' not in recommendations:
        return "No recommendations available."
    
    text = ""
    for idx, rec in enumerate(recommendations['recommendations'], 1):
        if language == 'Urdu':
            text += f"\n{idx}. {rec['doctor_name']} - {rec.get('specialization_ur', rec.get('specialization', 'N/A'))}"
        else:
            text += f"\n{idx}. {rec['doctor_name']} - {rec['specialization_en']}"
    
    return text


def parse_appointment_selection(patient_response, recommendations):
    """Parse patient's final doctor selection"""
    try:
        patient_response_lower = patient_response.lower()
        
        # Find which doctor they selected (1, 2, 3, or doctor name)
        selected_doctor = None
        for idx, rec in enumerate(recommendations['recommendations']):
            if str(idx + 1) in patient_response or \
               rec['doctor_name'].lower() in patient_response_lower or \
               any(word in patient_response_lower for word in rec['doctor_name'].lower().split()):
                selected_doctor = rec
                break
        
        if not selected_doctor:
            # Default to first doctor if unclear
            selected_doctor = recommendations['recommendations'][0]
        
        return {
            'doctor_name': selected_doctor['doctor_name'],
            'specialization': selected_doctor.get('specialization_en', selected_doctor.get('specialization', 'General Physician')),
            'selected_date': selected_doctor['available_date'],
            'selected_time': selected_doctor['available_time']
        }
        
    except Exception as e:
        return None




def update_medical_note_with_appointment(appointment_details):
    """Update medical note with concise appointment info"""
    current_note = st.session_state.medical_note
    
    appointment_section = f"""
{'='*50}
APPOINTMENT SCHEDULED
{'='*50}

Doctor: {appointment_details['doctor_name']}
Specialization: {appointment_details['specialization']}
Date: {appointment_details['selected_date']}
Time: {appointment_details['selected_time']}
Booking Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

{'='*50}
"""
    
    # Add appointment section at the beginning
    updated_note = appointment_section + "\n" + current_note
    
    return updated_note


def generate_pdf_note():
    """Generate PDF version of the medical note with clean formatting"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
    
    # Get styles
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title = Paragraph("MEDICAL ASSESSMENT NOTE", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 24))
    
    # Clean and format the note content
    note_content = st.session_state.medical_note
    
    # Remove asterisks and clean up formatting
    note_content = note_content.replace('*', '')
    note_content = note_content.replace('---', '')
    
    # Split into lines and process
    lines = note_content.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:  # Skip empty lines
            continue
            
        # Check if it's a section header (all caps or ends with colon)
        if (line.isupper() and len(line) > 3) or line.endswith(':'):
            # Section headers
            p = Paragraph(line, styles['Heading2'])
            story.append(Spacer(1, 12))
            story.append(p)
            story.append(Spacer(1, 6))
        elif line.startswith('-') or line.startswith('•'):
            # Bullet points
            clean_line = line.lstrip('- •').strip()
            p = Paragraph(f"• {clean_line}", styles['Normal'])
            story.append(p)
            story.append(Spacer(1, 3))
        elif line[0].isdigit() and '.' in line[:3]:
            # Numbered lists
            p = Paragraph(line, styles['Normal'])
            story.append(p)
            story.append(Spacer(1, 3))
        else:
            # Regular paragraphs
            if len(line) > 20:  # Only add substantial content
                p = Paragraph(line, styles['Normal'])
                story.append(p)
                story.append(Spacer(1, 6))
    
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

# Display Medical Note (English only)
def display_medical_note():
    patient_name = st.session_state.patient_data['name']
    st.markdown(f"### 📋 Medical Assessment Note for {patient_name}")
    
    st.markdown('<div class="medical-note">', unsafe_allow_html=True)
    st.text(st.session_state.medical_note)
    st.markdown('</div>', unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        pdf_bytes = generate_pdf_note()
        filename = f"voice-assessment-{patient_name.replace(' ', '-')}-{datetime.now().strftime('%Y-%m-%d')}.pdf"
        button_text = "📥 Download PDF Note"
        
        st.download_button(
            label=button_text,
            data=pdf_bytes,
            file_name=filename,
            mime="application/pdf",
            type="primary"
        )
    
    with col2:
        button_text = "🖨️ Print Note"
        
        if st.button(button_text):
            st.markdown("**Print Instructions:** Use Ctrl+P (Cmd+P on Mac) to print this page")
    
    with col3:
        button_text = "👨‍⚕️ Send to Doctor"
        success_text = "✅ Note prepared for doctor review"
        
        if st.button(button_text):
            st.success(success_text)
            st.balloons()
    
    # Additional information
    st.markdown("---")
    st.markdown("### 📊 Additional Information")
    st.info(f"**Note:** This assessment was conducted in {st.session_state.assessment_language} with voice interaction support.")
    
    total_exchanges = len(st.session_state.conversation)
    st.markdown(f"- **Total Exchanges:** {total_exchanges} messages")
    st.markdown(f"- **Assessment Language:** {st.session_state.assessment_language}")
    st.markdown(f"- **Voice Feature:** {'Enabled' if st.session_state.voice_enabled else 'Disabled'}")

# Main Application
def main():
    initialize_session_state()
    setup_openai()
    
    # Header (English only)
    header_html = """
    <div class="main-header">
        <h1>🏥 Voice-Enabled Medical Assistant</h1>
        <p>Pre-consultation Assessment with Multilingual Symptom Assessment</p>
    </div>
    """
    
    st.markdown(header_html, unsafe_allow_html=True)
    
    # Voice status indicator
    if st.session_state.current_step == 'assessment':
        st.success(f"🔊 Voice interaction is ACTIVE for {st.session_state.assessment_language} assessment")
    else:
        st.success("🔊 Voice interaction is READY - Available during symptom assessment")
    
    # Step indicator
    show_step_indicator()
    
    # Route to appropriate step
    if st.session_state.current_step == 'patient_info':
        collect_patient_info()
    elif st.session_state.current_step == 'vitals':
        collect_vitals()
    elif st.session_state.current_step == 'assessment':
        conduct_assessment()
    elif st.session_state.current_step == 'medical_note':
        display_medical_note()

if __name__ == "__main__":
    main()
