from transformers import pipeline
import json
from search import SearchProvider
from statistics import multimode
from math import ceil
import sys

class SentimentAnalyzer:
    def __init__(self):
        self.governor_data_file_name = "governors_data.json"
        self.sentiment_pipeline = pipeline("sentiment-analysis")
        self.campaign_keywords = ["education", "healthcare", "infrastructure", "security"]

    def analyze(self):
        governor_articles = self.get_governor_articles()
        self.perform_sentiment_analysis(governor_articles)

    def perform_sentiment_analysis(self, governor_articles: dict):
        sentiment_for_governor_per_keyword = {}
        total_article_count = len(governor_articles.keys()) * len(self.campaign_keywords) * 5
        article_count = 0
        for governor, articles_per_keyword in governor_articles.items():
            sentiment_per_keyword = {}
            for keyword, articles in articles_per_keyword.items():
                for article in articles:
                    url = article["url"]
                    main_text = SearchProvider.extract_main_text(url)
                    if main_text:
                        sentiment_result = self.sentiment_pipeline(main_text, truncation=True)
                        if sentiment_result:
                            condensed_sentiment_result = self.condense_sentiment_result(sentiment_result)
                            sentiment_per_keyword[keyword] = condensed_sentiment_result
                    else:
                        print(f"No text extracted from the article: {url}")
                article_count += 5
            progress = int(article_count * 100/total_article_count)
            sys.stdout.write(f"Performing sentiment analysis...{'=' * (ceil(progress/10))}>{progress}%\r")
            sys.stdout.flush()
            sentiment_for_governor_per_keyword[governor] = sentiment_per_keyword
        with open("sentiment_result.json", "w") as file:
            json.dump(sentiment_for_governor_per_keyword, file)
        governors_data = self.get_governors_data()
        result = []
        for governor in governors_data:
            governor_name =  governor["governor"]
            sentiment_per_keyword = sentiment_for_governor_per_keyword[governor_name]
            mode = multimode(sentiment_per_keyword.values())
            governor["sentiment"] = "NEUTRAL" if len(mode) > 1 else mode[0]
            governor["breakdown"] = sentiment_per_keyword
            result.append(governor)
        with open("governors_data_with_sentiment.json", "w") as file:
            json.dump(result, file)
        print("Sentiment analysis results saved to governors_data_with_sentiment.json")

    def condense_sentiment_result(self, sentiment_result: list) -> str:
        stripped_sentiment_results = [item["label"] for item in sentiment_result]
        positive_count = stripped_sentiment_results.count("POSITIVE")
        negative_count = stripped_sentiment_results.count("NEGATIVE")
        if positive_count > negative_count:
            return "POSITIVE"
        elif negative_count > positive_count:
            return "NEGATIVE"
        else:
            return "NEUTRAL"

    def get_governor_articles(self) -> dict:
        cached_governors_articles = self.get_cached_governor_articles()
        if cached_governors_articles is not None:
            print("Governor articles already collected. Skipping...")
            return cached_governors_articles
        print("No Governor articles found. Collecting articles for each governor...")
        governors_data = self.get_governors_data()
        articles_for_governor_per_keyword = {}
        for governor in governors_data:
            name = governor["governor"]
            state = governor["state"]
            articles_per_keyword = {}
            for keyword in self.campaign_keywords:
                search_query = self.build_search_query_for_governor(name, state, keyword)
                print(f"Searching for articles about {name}... Search query: {search_query}")
                articles = SearchProvider(search_query).search_articles()
                articles_per_keyword[keyword] = articles
            articles_for_governor_per_keyword[name] = articles_per_keyword

        output_file = "governor_articles.json"
        with open(output_file, "w") as file:
            json.dump(articles_for_governor_per_keyword, file)
            print(f"Governor articles saved to {output_file}")
        return articles_for_governor_per_keyword

    def get_cached_governor_articles(self) -> dict:
        """
        Loads the cached governor articles from a JSON file.
        """
        try:
            with open("governor_articles.json", "r") as file:
                data = json.load(file)
                return data
        except FileNotFoundError:
            return None

    def build_search_query_for_governor(self, name: str, state: str, keyword: str) -> str:
        """
        Builds a search query for a specific governor.
        """
        return f"{name} {state} {keyword} {self.get_news_search_filter()}"


    def get_governors_data(self) -> dict:
        """
        Loads the governors data from a JSON file."""
        with open(self.governor_data_file_name, "r") as file:
            data = json.load(file)
            return data
        
    def get_news_search_filter(self) -> str:
        news_channels = [
            "guardian.ng",
            "channelstv.com",
            "bbc.com",
            "legit.ng",
            "dailypost.ng",
            "aljazeera.com",
            "pulseng.com",
            "theguardian.com",
        ]
        news_search_filter = " OR ".join(
            [f"site:{channel}" for channel in news_channels])
        return news_search_filter