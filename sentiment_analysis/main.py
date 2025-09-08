from sentiment import SentimentAnalyzer
from dotenv import load_dotenv

if __name__ == "__main__":
    load_dotenv()

    sentiment_helper = SentimentAnalyzer()
    sentiment_helper.analyze()