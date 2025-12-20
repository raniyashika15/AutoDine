

https://github.com/user-attachments/assets/b60d3b9c-6957-4149-95e0-dbde2cccd809

# 🍽️ WhatsApp Restaurant Booking Bot (AI Powered)

An **AI-powered WhatsApp chatbot** that allows users to **book restaurant tables**, check availability, and receive intelligent responses using **LangGraph, LangChain, LLMs, and Twilio**.

---

## 🚀 Features

* 📱 WhatsApp-based table booking
* 🤖 AI-powered conversation handling
* 🧠 Intelligent intent classification (book / cancel / chat)
* 📅 Date & time extraction and formatting
* ⏰ Real-time slot availability checking
* 🗄️ PostgreSQL database integration
* 🔄 Multi-turn conversation support using LangGraph
* 🔐 Secure environment variable handling

---

## 🛠️ Tech Stack

* **Python**
* **Flask**
* **LangChain**
* **LangGraph**
* **Groq LLM (LLaMA 3.1)**
* **Twilio WhatsApp API**
* **PostgreSQL**
* **Pydantic**
* **dotenv**

---

## 📂 Project Structure

```
├── backend.py
├── main.py
├── prompts.py
├── booking_slot_checker_prompt.py
├── tools.py
├── pydantic_models.py
├── requirements.txt
├── README.md
├── .env (not pushed to GitHub)
├── .gitignore
```

---

## ⚙️ Setup Instructions

### 1️⃣ Clone Repository

```bash
git clone https://github.com/<your-username>/whatsapp-restaurant-booking-bot.git
cd whatsapp-restaurant-booking-bot
```

---

### 2️⃣ Create Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/Mac
.venv\Scripts\activate      # Windows
```

---

### 3️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

---

### 4️⃣ Configure Environment Variables

Create a `.env` file:

```env
TWILIO_ACCOUNT_SID=your_sid
TWILIO_AUTH_TOKEN=your_token
TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886
GROQ_API_KEY=your_groq_key
```

---

### 5️⃣ Run Flask Server

```bash
python main.py
```

---

### 6️⃣ Configure Twilio Webhook

Set webhook URL in Twilio console:

```
POST http://<your-ngrok-url>/whatsapp
```

---

## 💬 Example Conversation

```
User: My name is Yashika, I want to book a table for tomorrow at 2 PM for 4 people
Bot: ✅ Your table for 4 people is booked for tomorrow at 2 PM under the name Yashika.
```

---

## 👩‍💻 Contributors

* **Yashika Rani** – Backend & AI Logic
* **Team Member Name** – (Add role)

---

## 📜 License

This project is for **educational & academic use**.

---

⭐ If you like this project, don’t forget to star it!
