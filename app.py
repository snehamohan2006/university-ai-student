import streamlit as st
import sqlite3
import os
import tempfile
import faiss
import numpy as np

from groq import Groq
from dotenv import load_dotenv

from sentence_transformers import SentenceTransformer

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader

from deep_translator import GoogleTranslator
from gtts import gTTS

from streamlit_mic_recorder import mic_recorder

import speech_recognition as sr



load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

client = Groq(api_key=api_key)



st.set_page_config(
    page_title="University AI Assistant",
    page_icon="🎓",
    layout="wide"
)



conn = sqlite3.connect(
    "students.db",
    check_same_thread=False
)

cursor = conn.cursor()

# ==================================
# CREATE TABLES
# ==================================

cursor.execute("""
CREATE TABLE IF NOT EXISTS students (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    name TEXT,
    usn TEXT UNIQUE,
    department TEXT,
    semester TEXT,
    email TEXT UNIQUE,
    password TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS chat_history (

    id INTEGER PRIMARY KEY AUTOINCREMENT,

    student_id INTEGER,

    role TEXT,

    message TEXT
)
""")

conn.commit()



if "logged_in" not in st.session_state:
    st.session_state.logged_in = False



st.title("🎓 Generative AI University Assistant")



menu = st.sidebar.selectbox(
    "Menu",
    ["Login", "Register"]
)


if menu == "Register":

    st.subheader("📝 Student Registration")

    name = st.text_input("Name")

    usn = st.text_input("USN")

    department = st.selectbox(
        "Department",
        [
            "CSE",
            "ISE",
            "ECE",
            "EEE",
            "MECH",
            "CIVIL"
        ]
    )

    semester = st.selectbox(
        "Semester",
        [
            "1","2","3","4",
            "5","6","7","8"
        ]
    )

    email = st.text_input("Email")

    password = st.text_input(
        "Password",
        type="password"
    )

    if st.button("Register"):

        if (
            name and usn and department
            and semester and email and password
        ):

            try:

                cursor.execute("""
                INSERT INTO students
                (
                    name,
                    usn,
                    department,
                    semester,
                    email,
                    password
                )

                VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    name,
                    usn,
                    department,
                    semester,
                    email,
                    password
                ))

                conn.commit()

                st.success(
                    "Registration Successful!"
                )

            except:

                st.error(
                    "Email or USN already exists!"
                )

        else:

            st.warning(
                "Please fill all details."
            )


elif menu == "Login":

    st.subheader("🔐 Student Login")

    email = st.text_input("Email")

    password = st.text_input(
        "Password",
        type="password"
    )

    if st.button("Login"):

        cursor.execute("""
        SELECT * FROM students
        WHERE email=? AND password=?
        """, (email, password))

        user = cursor.fetchone()

        if user:

            st.session_state.logged_in = True

            st.session_state.student_id = user[0]

            st.session_state.name = user[1]

            st.session_state.department = user[3]

            st.session_state.semester = user[4]

            st.success("Login Successful!")

            st.rerun()

        else:

            st.error("Invalid Credentials")


if st.session_state.logged_in:

    st.sidebar.success(
        f"Welcome {st.session_state.name}"
    )


    if st.sidebar.button("🆕 New Chat"):

        cursor.execute("""
        DELETE FROM chat_history
        WHERE student_id=?
        """, (st.session_state.student_id,))

        conn.commit()

        st.success("New Chat Started!")

        st.rerun()

    

    if st.sidebar.button("Logout"):

        st.session_state.logged_in = False

        st.rerun()

    

    st.info(
        f"""
        👤 Student: {st.session_state.name}

        🎓 Department: {st.session_state.department}

        📚 Semester: {st.session_state.semester}
        """
    )

   

    language = st.sidebar.selectbox(
        "Choose Language",
        ["English", "Kannada"]
    )

    

    uploaded_files = st.sidebar.file_uploader(
        "Upload University PDFs",
        type=["pdf"],
        accept_multiple_files=True
    )

    documents = []

    if not os.path.exists("data"):
        os.makedirs("data")

    if uploaded_files:

        for uploaded_file in uploaded_files:

            file_path = os.path.join(
                "data",
                uploaded_file.name
            )

            with open(file_path, "wb") as f:
                f.write(uploaded_file.read())

            loader = PyPDFLoader(file_path)

            docs = loader.load()

            documents.extend(docs)

        st.sidebar.success(
            "PDF Uploaded Successfully!"
        )

   

    st.subheader("🤖 AI Assistant")

    cursor.execute("""
    SELECT role, message
    FROM chat_history
    WHERE student_id=?
    """, (st.session_state.student_id,))

    previous_chats = cursor.fetchall()

    for chat in previous_chats:

        with st.chat_message(chat[0]):

            st.markdown(chat[1])

    

    st.subheader("🎤 Voice Assistant")

    audio = mic_recorder(
        start_prompt="Start Recording",
        stop_prompt="Stop Recording",
        just_once=True
    )

    voice_text = ""

    if audio:

        recognizer = sr.Recognizer()

        wav_path = "temp.wav"

        with open(wav_path, "wb") as f:
            f.write(audio["bytes"])

        try:

            with sr.AudioFile(wav_path) as source:

                audio_data = recognizer.record(source)

                voice_text = recognizer.recognize_google(
                    audio_data
                )

                st.success(
                    f"You said: {voice_text}"
                )

        except:

            st.error(
                "Could not recognize voice."
            )

   

    typed_question = st.chat_input(
        "Ask any university related question..."
    )

    question = typed_question or voice_text

   

    if question:

    

        cursor.execute("""
        INSERT INTO chat_history
        (student_id, role, message)

        VALUES (?, ?, ?)
        """, (
            st.session_state.student_id,
            "user",
            question
        ))

        conn.commit()

        with st.chat_message("user"):

            st.markdown(question)


        if language == "Kannada":

            translated_question = (
                GoogleTranslator(
                    source='auto',
                    target='en'
                ).translate(question)
            )

        else:

            translated_question = question

        

        retrieved_text = ""

        if documents:

            text_splitter = (
                RecursiveCharacterTextSplitter(
                    chunk_size=500,
                    chunk_overlap=50
                )
            )

            texts = text_splitter.split_documents(
                documents
            )

            text_contents = [
                doc.page_content
                for doc in texts
            ]

            embedding_model = (
                SentenceTransformer(
                    'all-MiniLM-L6-v2'
                )
            )

            embeddings = embedding_model.encode(
                text_contents
            )

            dimension = embeddings.shape[1]

            index = faiss.IndexFlatL2(
                dimension
            )

            index.add(np.array(embeddings))

            question_embedding = (
                embedding_model.encode(
                    [translated_question]
                )
            )

            D, I = index.search(
                np.array(question_embedding),
                k=5
            )

            for i in I[0]:

                retrieved_text += (
                    text_contents[i] + "\n"
                )


        prompt = f"""
        You are an intelligent AI University Student Support Assistant.

        Help students with:

        - syllabus
        - attendance
        - placements
        - exams
        - internships
        - projects
        - technical subjects
        - academic rules
        - semester guidance
        - AI learning
        - university notices

        Student Information:

        Name:
        {st.session_state.name}

        Department:
        {st.session_state.department}

        Semester:
        {st.session_state.semester}

        University Context:
        {retrieved_text}

        Instructions:

        1. Give accurate answers.

        2. Use university context if available.

        3. If no PDF answer exists,
        answer generally.

        4. Keep answers student-friendly.

        Student Question:
        {translated_question}
        """

      

        with st.spinner("Thinking..."):

            response = (
                client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ]
                )
            )

            answer = (
                response.choices[0]
                .message.content
            )

        

        if language == "Kannada":

            final_answer = (
                GoogleTranslator(
                    source='en',
                    target='kn'
                ).translate(answer)
            )

        else:

            final_answer = answer

       

        cursor.execute("""
        INSERT INTO chat_history
        (student_id, role, message)

        VALUES (?, ?, ?)
        """, (
            st.session_state.student_id,
            "assistant",
            final_answer
        ))

        conn.commit()


        with st.chat_message("assistant"):

            st.markdown(final_answer)

        

        try:

            tts = gTTS(final_answer)

            tmp_file = tempfile.NamedTemporaryFile(
                delete=False,
                suffix=".mp3"
            )

            tts.save(tmp_file.name)

            st.audio(tmp_file.name)

        except:

            st.warning(
                "Voice output unavailable."
            )