
# 🔐 Digital Evidence Management System

A Python-based digital forensics project for managing digital evidence, verifying file integrity, and maintaining basic Chain of Custody records.

## ✨ Features

- Digital evidence upload and registration
- SHA-256 hash generation
- Evidence integrity verification
- SQLite database management
- Basic Chain of Custody tracking
- Investigator and case details
- Responsive dark-themed dashboard

## 🛠️ Technologies Used

- Python
- Flask
- SQLite
- HTML & CSS
- SHA-256 Hashing

## 📁 Project Structure

digital-evidence-management-system/
│
├── app.py
├── database.py
├── forensic_utils.py
├── requirements.txt
├── .gitignore
│
├── templates/
│   ├── index.html
│   ├── evidence.html
│   └── custody.html
│
└── static/
    └── style.css

## ⚙️ Installation

1. Clone the repository:

   git clone https://github.com/silmiali/digital-evidence-management-system.git

2. Open the project folder:

   cd digital-evidence-management-system

3. Install dependencies:

   pip install -r requirements.txt

4. Run the application:

   python app.py

5. Open in your browser:

   http://127.0.0.1:5000

## 🔍 How It Works

1. Upload a digital evidence file.
2. Enter the case ID and investigator name.
3. Generate its SHA-256 hash.
4. Store evidence details in SQLite.
5. Verify file integrity whenever required.
6. View basic Chain of Custody records.

## ⚠️ Disclaimer

This project is developed for educational and learning purposes. It is a basic prototype and is not a production-grade forensic evidence platform. It does not provide tamper-proof audit logging or certified forensic acquisition.

## 👩‍💻 Author

**Silmi Ali**

Digital & Cyber Forensics | Cybersecurity | Network Security

[GitHub](https://github.com/silmiali)
