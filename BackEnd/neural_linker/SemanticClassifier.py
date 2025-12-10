from sentence_transformers import SentenceTransformer, util
import json
from collections import OrderedDict
import pandas as pd
import numpy as np
import time

"""
A machine learning class that classifies sentences to words by matching
their semantic similarity.
"""


class SemanticClassifier:
    """
    Construct the class. Loads the word database, along with the dataset used to classify.
    """

    def __init__(self):
        # Make a dictionary of words and their associated entity
        with open('../TITLE_TO_URL_DATA.json', 'r') as openfile:
            self.dictionary = json.load(openfile, object_pairs_hook=OrderedDict)
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        # words with videos
        self.words = sorted(self.dictionary.keys())
        """
        # Dataset of various sentences to compare the context to
        self.dataset = pd.read_csv("../BackEndTests/dataset_tests.csv")
        # Sentences with associated words
        self.in_data = self.dataset[self.dataset["In Dataset"] == "TRUE"][:10]

        self.in_data_encoded = self.model.encode(list(self.in_data["Context"]), convert_to_tensor=True)
        # Sentences without them
        self.not_in_data = self.model.encode(self.dataset[self.dataset["In Dataset"] != "TRUE"],
                                         convert_to_tensor=True)
        """

    def match(self, context, word):
        if word[0] == 'b':
            word = word[2:-1]

        sentence = context.split(word)
        context_a = self.model.encode([context] * len(self.words), convert_to_tensor=True)
        context_b = self.model.encode([f"{sentence[0]} {alternative} {sentence[1]}"
                                       for alternative in self.words])

        cosine_scores = util.cos_sim(context_a, context_b)
        cosine_scores = [float(cosine_scores[i][i]) for i in range(len(cosine_scores))]
        top_candidates = [(self.words[i], self.dictionary[self.words[i]])
                          for i in np.argsort(cosine_scores)[::-1][:10]]


        return top_candidates

def main():
    classifier = SemanticClassifier()
    number_tests = 30
    test_data = pd.read_csv("../BackEndTests/dataset_tests.csv")
    test_data = test_data.sample(len(test_data))
    start = time.time()

    for i in range(number_tests):
        word = test_data["Hyperlink Text"].iloc[i]
        context = test_data["Context"].iloc[i]
        candidates = classifier.match(context, word)
        print(f"{word}: {[i[0] for i in candidates]}")
    end = time.time()
    print(f"time taken: {end - start}, per item: {(end - start) / number_tests}")


if __name__ == "__main__":
    main()





