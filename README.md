# 🚀 Kaizen – AI-Powered Interview Preparation Platform

**Kaizen** is an AI-powered interview preparation platform that helps users improve their technical interview skills through personalized questions, interactive answer evaluation, and detailed performance reports.

Users can upload their resumes or enter specific technical skills. Kaizen analyzes the provided information, generates relevant interview questions, evaluates user responses using AI, and provides feedback to help them improve their interview performance.

## ✨ Key Features

- **Resume-Based Question Generation:** Upload a PDF resume and generate personalized interview questions based on your skills and experience.
- **Skill-Based Interviews:** Generate technical interview questions by entering skills such as Python, FastAPI, SQL, and more.
- **Interactive Interviews:** Answer interview questions using text or voice input.
- **AI-Powered Evaluation:** Evaluate answers using LLMs and provide relevant feedback.
- **Performance Reports:** Generate detailed reports highlighting answer quality, strengths, and areas for improvement.
- **RAG Integration:** Retrieve relevant information from resume content to improve question generation.
- **Interview History:** Maintain interview sessions and track previous performance.

## ⚙️ How It Works

1. **Upload Resume / Enter Skills** – Provide a PDF resume or enter your technical skills.
2. **Resume Processing** – Extract and process relevant information from the uploaded resume.
3. **Question Generation** – Generate personalized technical interview questions using AI.
4. **Answer Submission** – Respond to questions through text or voice.
5. **AI Evaluation** – Analyze answers and generate feedback.
6. **Performance Report** – Review your interview results and identify improvement areas.

## 🏗️ Architecture

```text
          User
           |
           v
   Resume / Skills Input
           |
           v
    FastAPI Backend
           |
           v
    Resume Processing
           |
           v
      RAG Pipeline
   (Embeddings + ChromaDB)
           |
           v
    AI Question Generation
           |
           v
     Interview Session
           |
           v
    Text / Voice Answers
           |
           v
      AI Evaluation
           |
           v
    Performance Report
```

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Frontend | React Native |
| Backend | Python, FastAPI |
| AI / LLM | Google Gemini, Groq |
| AI Framework | LangChain |
| Vector Database | ChromaDB |
| Embeddings | Sentence Transformers (MiniLM-L6-v2) |
| PDF Processing | PyPDF |
| Database | PostgreSQL / Neon |
| Deployment | Render |

## 🧠 AI & RAG Implementation

Kaizen uses Retrieval-Augmented Generation (RAG) to make interview preparation more relevant to the user's resume.

The process includes:

- Extracting text from uploaded PDF resumes.
- Splitting extracted content into smaller chunks.
- Generating embeddings using MiniLM-L6-v2.
- Storing and retrieving relevant information using ChromaDB.
- Using retrieved context to support personalized question generation.

## 🔌 API Integration

**Question Generation Endpoint**

`POST /generate-questions-from-skills`

Generates interview questions based on the user's selected technical skills.

The endpoint returns:
- Session ID
- Generated interview questions

Other API endpoints handle answer submission, AI evaluation, and performance report generation.

## 🎯 Project Objectives

- Make technical interview preparation more accessible.
- Generate personalized interview questions.
- Provide AI-powered answer evaluation.
- Help users understand their strengths and weaknesses.
- Improve interview readiness through continuous practice.

## 🔮 Future Enhancements

- Advanced interview analytics.
- Personalized learning recommendations.
- Improved voice-based interview experience.
- Progress tracking across multiple interview sessions.
- More technical domains and interview categories.

## 👨‍💻 Developer

**Katta Bharani**

- GitHub: [bharanikatta28](https://github.com/bharanikatta28)
- LinkedIn: [Katta Bharani](https://www.linkedin.com/in/katta-bharani-a4006038a/)

---

⭐ If you find this project interesting, consider giving the repository a star!
