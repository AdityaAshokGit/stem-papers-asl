from transformers import AutoModelForSequenceClassification, pipeline, AutoTokenizer
import pandas as pd
import re

"""
The interface between the BERT model and the backend
"""

model_base = "prajjwal1/bert-tiny"

class BERTInterface:
    def __init__(self, first_model_location, label_file):
        """
        Initialize the interface.
        :param first_model_location: Where the bert model is saved
        :param label_file: where the label file that translates integers
            to actual words is.
        """
        # Translates integers to words
        self.wiki_data = pd.read_csv(label_file)
        self.translation_dict = {row["Wikipedia link"]: row["Term"] for i, row in self.wiki_data.iterrows()}
        self.labels = sorted(self.wiki_data["Wikipedia link"])
        self.label_dict = {j: i for i, j in enumerate(self.labels)}

        # load in the model
        self.tokenizer = AutoTokenizer.from_pretrained(model_base, model_max_length=512)
        self.model = AutoModelForSequenceClassification.from_pretrained(first_model_location, local_files_only=True)
        self.BERT_pipeline = pipeline("text-classification", model=self.model, tokenizer=self.tokenizer)

    def clean_word(self, word):
        """
        Cleans up the word so it can be looked up in the database
        :param word: the word to clean up
        :return: the cleaned up word
        """
        processed_word = word.lower()
        processed_word = re.sub('[^a-zA-Z]', '', processed_word)
        processed_word = re.sub(r'\s+', '', processed_word)

        return processed_word

    def classify(self, word, context, number_of_examples=10):
        """
        Quickly classifies the word to the dataset given
        :param word: word to classify
        :param context: first 400 characters of the page
        :param number_of_examples: number of predictions and scores to return
        :return: list of form [word, confidence score]
        """
        input_string = f"{context} -- the word {word} refers to which label?"
        output = self.BERT_pipeline(input_string, top_k=number_of_examples)

        output = [(self.labels[int(re.search(r"([\d]+)", i["label"]).group(1))], i["score"]) for i in output]
        output = [(self.clean_word(self.translation_dict[i[0]]), i[1]) for i in output]

        return output

def main():
    interface = BERTInterface("./neural_linker/BERTSimple",
                              "neural_linker/DataCompaction/Datasets/word_to_wikipedia.csv")
    print(interface.classify("Romeo and Juliet", "Repeated Use of a Source - MLA Style Guide - Subject Guides at North Island College Skip to Main Content It looks like you're using Internet Explorer 11 or older. This website works best with modern browsers such as the latest versions of Chrome, Firefox, Safari, and Edge. If you continue with this browser, you may see unexpected results. LibrarySubject GuidesSubject GuidesMLA Style GuideRepeated ", 5))

if __name__ == '__main__':
    main()