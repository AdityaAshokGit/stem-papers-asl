
import wikipediaapi
import pandas as pd
import time

"""
A dataset for taking all the categories and selecting the best to represent
a spanning set of all entries.

For example, you might have an arbitrary dataset like:
Lion
Ghana
America
Mountain Lion

You could use this tool to find the dataset "related to Africa", "Felines"

If you have an extremely large dataset, this is helpful because having an extremely
large number of outputs can be difficult to train, especially if the data for
each individual output is small, but a huge dataset is available for each term individually.
"""


class CategoryCompaction:
    def __init__(self, title_file):
        """
        init function: The class needs to know the wikipedia article names it's looking for.
        After receiving those, it initializes a list of all categories for each article
        provided.
        :param title_file: The file of wikipedia articles it's looking for.
        """
        # Get a list of all the titles
        self.data = {"Titles": pd.read_csv(title_file)["Wikipedia link"]}
        # Wikipedia API for searching categories
        self.wiki = wikipediaapi.Wikipedia('en')

        # Wikipedia's api is slow, so if a cached version is available, use it
        # cat dict: category dictionary, of form article: {categories}
        cached_categories_file = "Datasets/cached_categories.csv"
        try:
            data = pd.read_csv(cached_categories_file, index_col=0)
            self.cat_dict = self.cat_dict_from_csv(data)

        # No cached file, search it yourself
        except FileNotFoundError:
            self.cat_dict = self.cat_dict_from_scratch()

    def cat_dict_from_csv(self, dataset):
        """
        Builds the category dictionary from a cached file
        :param dataset: pandas dataset version of the cached category data.
        :returns: built category dictionary
        """
        return {row["article"]: set(row["categories"][1:-1].split(',')) for index, row in dataset.iterrows()}

    def cat_dict_from_scratch(self):
        """
        Builds the category dictionary from a cached file using wikipedia's API.
        This will take a while! Wikipedia only allows 2000 or so queries per hour on a good day.
        :returns: built category dictionary
        """
        # Dictionary to ouput eventually
        article_to_cat = {}

        # Used to track progress. Wikipedia's API is slow!
        numbers_entered = 0
        total_to_go = len(self.data["Titles"])
        next_checkpoint = .01

        # For each articles in the dataset
        for entry in self.data["Titles"]:
            # Print progress
            if (numbers_entered / total_to_go) > next_checkpoint:
                print(f"{100 * numbers_entered/total_to_go}% done!")
                next_checkpoint += .1

            # categories
            cats = []
            # Time to wait to prevent the API from throttling
            wait_time = 4
            while len(cats) == 0:
                # Try to get the categories, sometimes they throttle
                try:
                    time.sleep(wait_time)
                    cats = [i for i in self.wiki.page(entry).categories.keys()]
                except ValueError:
                    wait_time *= 2
                    print(f"sleeping for {wait_time}!")
                    time.sleep(wait_time)

            # Add the categories to the set
            for cat in cats:
                if entry in article_to_cat:
                    article_to_cat[entry].add(cat)
                else:
                    article_to_cat[entry] = {cat}
            numbers_entered += 1
        # Cache the files, since it takes a while frequently
        self.save_to_csv(article_to_cat, "Datasets/cached_categories.csv")
        return article_to_cat

    def save_to_csv(self, dictionary, filename):
        """
        Cache the category data because wikipedia is slow.
        :param dictionary: The dictionary to save to disc
        :param filename: the name of the file to save to cache.
        """
        out_frame = pd.DataFrame(columns=["article", "categories"])

        for key, value in dictionary.items():
            out_frame = out_frame.append({"article": key, "categories": value}, ignore_index=True)

        out_frame.to_csv(filename)

    def invert_dict(self, article_dict):
        """
        Take the article to category dictionary and turn it into a article to category dictionary
        :param article_dict: article to category dictionary
        :returns: category to article dictionary.
        """
        cat_to_article = {}

        for entry in article_dict:
            cats = article_dict[entry]
            for cat in cats:
                if cat in cat_to_article:
                    cat_to_article[cat].add(entry)
                else:
                    cat_to_article[cat] = {entry}

        return cat_to_article

    def build_1_hot(self, article_dict):
        """
        Builds a one hot representation of the categories, alphabetized
        :param article dict: a dictionary of articles to categories
        :returns: one hot representation of each article's category ownership
        """
        cat_dict = self.invert_dict(article_dict)
        titles = list(article_dict.keys())

        one_hot_dict = {}
        for cat in cat_dict:
            one_hot_list = []
            for entry in titles:
                one_hot_list.append(1 if entry in cat_dict[cat] else 0)

            one_hot_dict[cat] = one_hot_list

        return one_hot_dict

    def find_best_entropy(self, data):
        """
        Finds which variable divides the dataset in 2 the most even.
        :param data: -- dictionary of articles to the categories they belong to
        :returns: sorted list of all categories, with the best dividing categories
        first.
        """
        one_hot = self.build_1_hot(data)
        entropy = {i[0]: (.5 - sum(i[1]) / len(i[1])) ** 2 for i in one_hot.items()}
        return sorted(entropy.items(), key=lambda x: x[1])[:10]