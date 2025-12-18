# Zwanski Live - Streamlit Version

A free sports and movies streaming aggregator that donates 100% of its revenue to UNHCR.

## Features

- 🎬 Movies from TMDB
- 📺 TV Shows with episode selector
- ⚽ Live Sports (coming soon)
- 🔍 Search functionality
- 💙 100% of ad revenue goes to UNHCR

## Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/zwanski-live.git
   cd zwanski-live
   ```

2. Create a virtual environment and activate it:
   ```bash
   # Windows
   python -m venv venv
   .\venv\Scripts\activate
   
   # Mac/Linux
   python3 -m venv venv
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Get a TMDB API key from [TMDB](https://www.themoviedb.org/settings/api)

5. Create a `.streamlit/secrets.toml` file and add your API key:
   ```toml
   TMDB_API_KEY = "your_api_key_here"
   ```

6. Run the app:
   ```bash
   streamlit run app.py
   ```

## Deployment

### Streamlit Cloud (Recommended)
1. Create a GitHub repository and push your code
2. Go to [Streamlit Cloud](https://share.streamlit.io/)
3. Click "New app" and connect your repository
4. Set the main file path to `app.py`
5. Add your TMDB API key in the secrets section
6. Deploy!

### Other Options
- **Heroku**: Use the provided `Procfile` and `setup.sh`
- **Docker**: Build and run with the included `Dockerfile`
- **Local**: Run with `streamlit run app.py`

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Disclaimer

This application is for educational purposes only. We do not host any content and are not responsible for any copyright issues.
