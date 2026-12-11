# 🔍 Plagiarism Checker

An intelligent plagiarism detection system designed to identify similarities between submitted newspaper headlines and existing news articles using the NewsAPI service.

## ✨ Features

- 🔎 **Plagiarism Detection:** Checks submitted headlines against existing news content.
- 🌐 **NewsAPI Integration:** Fetches news articles from external sources.
- 📊 **Similarity Checking:** Identifies matching or similar headline content.
- ⚡ **Automated Checking:** Reduces the effort required for manual plagiarism verification.
- 📄 **Results Display:** Presents matching results to help users identify potentially copied content.

## 🛠️ Technologies Used

- Python
- NewsAPI
- [Add your actual libraries and frameworks here]

## ⚙️ Installation

**1. Clone the repository**

```bash
git clone https://github.com/Abhilash-S-27/Plagiarism-checker-2.git
```

**2. Navigate to the project directory**

```bash
cd Plagiarism-checker-2
```

**3. Install dependencies**

```bash
pip install -r requirements.txt
```

**4. Configure NewsAPI**

Create a `.env` file if your project uses environment variables.

```env
NEWS_API_KEY=your_newsapi_key
```

Get your API key from:

https://newsapi.org/

## 🚀 Run the Project

Run the main Python file:

```bash
python main.py
```

Replace `main.py` with your actual entry-point filename if different.

## 🔄 How It Works

1. User enters a newspaper headline.
2. The application retrieves relevant news articles using NewsAPI.
3. The submitted headline is compared with retrieved content.
4. Similarities are analyzed.
5. The application displays potential matches and plagiarism results.

## 🔐 Security

- Keep API keys private.
- Never upload `.env` files containing secrets.
- Add sensitive configuration files to `.gitignore`.

## 👨‍💻 Author

**Abhilash S**

GitHub: https://github.com/Abhilash-S-27

## ⭐ Support

If you find this project useful, consider giving it a star!

---

**Built with Python ❤️**
