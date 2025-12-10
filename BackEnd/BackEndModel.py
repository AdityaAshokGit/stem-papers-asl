import io
import math
import spacy
import re
import json
from collections import OrderedDict
import requests
from BackEnd.BERTInterface import BERTInterface
from bs4 import BeautifulSoup


class ASL_Translator:
    def __init__(self):

        # Loading TITLE_TO_URL data stored as JSON file
        # Data sorted from the longest phrases to the shortest while storing
        with open('PREPROCESSED_ASL_PAGE_TITLE_TO_YOUTUBE_URL_DATA.json', 'r') as openfile:
            self.TITLE_TO_URL_MAP = json.load(openfile, object_pairs_hook=OrderedDict)

        self.YT_SEARCH_URL_STRING = "https://www.youtube.com/results?search_query=ASL+translation+for+"

        self.NLP = spacy.load("en_core_web_lg")
        self.stopwords = self.NLP.Defaults.stop_words

        self.SIMILARITY_THRESHOLD = 0.7
        self.MAX_SIMILAR_WORDS = 4

        self.context = ""
        self.BERTInterface = BERTInterface("./neural_linker/BERTSimple",
                                           "neural_linker/DataCompaction/Datasets/word_to_wikipedia.csv")

    def pre_process(self, list_of_words: list) -> list:
        """
        Pre-processes data to remove punctuations, whitespaces, new lines and stopwords

        Parameters:
            list_of_words : list
                input list of words that need to be pre-processed

        Returns:
            processed_words : list
                list of cleand and processed input words

        """

        processed_words = []

        for word in list_of_words:

            # Check for empty string
            if len(word) == 0:
                continue

            # Cleaning the text
            processed_word = word.lower()
            processed_word = re.sub('[^a-zA-Z]', '', processed_word)
            processed_word = re.sub(r'\s+', '', processed_word)

            # Removing stopwords
            if processed_word not in self.stopwords:
                processed_words.append(processed_word)

            # if processed_word not in nltk.corpus.stopwords.words('english'):
            #     processed_words.append(processed_word)

        return processed_words

    def search_keys(self, input_words):
        """
        Searches all of the keys in the dataset to see if any of the input words are in them
        :param input_words: The words passed into the back-end through Flask
        :return: translations: A list of tuples that links each found phrase to its video in the dataset
        original_phrases: Returns the original of each phrases, not the most similar found ones. This is
        important to return for the front-end to use.
        """
        # Turn the list of input words into a string
        input_string = " ".join(input_words).strip() + " "

        # Stores the links to translation videos
        translations = []

        # Stores the original phrases found in a list so that the front-end doesn't
        # check the wrong mappings for similar videos. This may seem unnecessary but I don't
        # want the user to think that we are getting videos for the found similar word.
        original_phrases = []

        # Stores embed links of direct matches in input words
        match_urls = []

        counter = 0
        # loop that checks for every key in database to see if ke (or phrase) is  in input words
        for key in self.TITLE_TO_URL_MAP.keys():
            if key in input_string:
                index = input_string.find(key)

                # Checks to make sure key is not a substring of a larger word
                if input_string[index - 1].isspace() and input_string[index + len(key)].isspace():
                    match_urls.append((key, self.TITLE_TO_URL_MAP[key].replace("watch?v=", "embed/")))
                    # Replaces phrase in input string with the location of translation link in the match_urls list
                    input_string = input_string.replace(key, '/' + str(counter) + '/')
                    counter += 1

        terms = input_string.strip().split()

        # Stores unique terms to prevent duplicate terms
        unique_terms = {}

        # Builds list of translation video links in accordance with the order of input words
        for term in terms:
            # Check for duplicate terms
            if term in unique_terms:
                continue

            # Handles links of direct matches by referencing link stored in match_urls list
            if len(term) == 3 and term[0] == '/' and term[2] == '/':
                # Appends embed link to video in database
                translations.append(match_urls[int(term[1])])
                original_phrases.append(match_urls[int(term[1])][0])
            else:
                # Search for a word beyond a certain threshold, If it's there, use the most similar one.
                # If not, use the search results.
                translations.append(self.find_similar_word(term, True))
                original_phrases.append(term)
            
            unique_terms[term] = 1

        return translations, original_phrases

    def find_similar_word(self, input_word, return_single_word):
        # Finds most similar words to input_word using Spacy module
        # If similar word exists in the database, matches input_word with corresponding ASL translation video url
        """
        Finds the most similar word to a word or phrase passed into the function
        :param input_word: The word or phrase to find the most similar word or phrase for
        :param return_single_word: Boolean that determines whether or not only the single most similar word
        should be returned.
        :return: Either the single most similar word along with its YouTube link or a list of the top
        MAX_SIMILAR_WORDS most similar words.
        """
        similarities = []

        temp = []

        input_word_NLP = self.NLP.vocab[input_word]


        # Checks for most similar words to input_word
        for word in self.TITLE_TO_URL_MAP.keys():
            compare_word = self.NLP.vocab[word]
            similarity_percentage = input_word_NLP.similarity(compare_word)

            if self.SIMILARITY_THRESHOLD <= similarity_percentage and word != input_word:
                similarities.append((word, similarity_percentage))

        # Get a similar number of candidates from the BERT model
        bert_similarities = self.BERTInterface.classify(input_word, self.context, max(len(similarities), 10))
        # Filter out too low confidence levels.
        bert_similarities = [i for i in bert_similarities if i[1] > .5]
        similarities_dict = {k: v for k, v in similarities}

        # add bert similarities to the previous similarities
        # If already in similarities, add the confidence score
        for k, v in bert_similarities:
            if k in similarities:
                similarities_dict[k] += v
            else:
                similarities_dict[k] = v
        similarities = [(k, v) for k, v in similarities_dict.items()]

        if len(similarities) != 0:

            # Sorting similar words found based on most similar to the least similar words
            similarities.sort(reverse=True, key=lambda pair: pair[1])

            if return_single_word:
                return tuple((similarities[0][0], self.TITLE_TO_URL_MAP[similarities[0][0]].replace("watch?v=", "embed/")))

            for i in range(len(similarities)):
                if similarities[i][0] in self.TITLE_TO_URL_MAP:
                    temp.append(tuple((similarities[i][0], self.TITLE_TO_URL_MAP[similarities[i][0]].replace("watch?v=", "embed/"))))

                if len(temp) == self.MAX_SIMILAR_WORDS:
                    break
        elif return_single_word:
            return tuple([input_word, self.YT_SEARCH_URL_STRING + input_word])

        return temp

    def access_map(self, input_words: list):
        # 1. Turn the input_words List into a string.
        # 2. For every key in the dictionary, see if it is in the string.
        # 3. If it is, then return that direct map and remove those words from the list.
        """
        For every word or phrase passed into the function, return the most similar words or phrases
        in the database paired with their associated YouTube video or YouTube search URL.
        :param input_words: The words or phrases passed into the model through Flask
        :return: The most similar words or phrases
        in the database paired with their associated YouTube video or YouTube search URL, as well as
        a list of the MAX_SIMILAR_WORDS most similar words.
        """
        urls = []
        similar_translations = {}
        original_phrases = []

        # Pre-process input words to remove punctuations, whitespaces, new lines and stopwords
        input_words = self.pre_process(input_words)

        if len(input_words) == 0:
            return urls, similar_translations, original_phrases

        urls, original_phrases = self.search_keys(input_words)

        searched_words = set(map(lambda x: x[0], urls))
        # Call function using input words but store using searched_words

        for word in input_words:

            if word in similar_translations:
                continue

            similar_words = self.find_similar_word(word, False)
            similar_translations[word] = []

            temp = []

            if similar_words:
                for similar_word in similar_words:
                    if similar_word not in urls:
                        temp.append(similar_word)

            similar_translations[word].append(temp)

            similar_translations[word].append(self.YT_SEARCH_URL_STRING + word)

        return urls, similar_translations, original_phrases

    def scrape(self, scraped_data):
        """
        scrape text from HTML to be used for the BERT model
        :param scraped_data: the scraped_data from the url that the input comes from
        :return: the context of the current HTML page
        """

        # store the content of the webpage
        html = scraped_data.text


        # Referenced from
        # https://stackoverflow.com/questions/328356/extracting-text-from-html-file-using-python
        soup = BeautifulSoup(html, features="html.parser")

        # kill all script and style elements
        for script in soup(["script", "style"]):
            script.extract()  # rip it out

        # get text
        text = soup.get_text()

        # break into lines and remove leading and trailing space on each
        lines = (line.strip() for line in text.splitlines())
        # break multi-headlines into a line each
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        # drop blank lines
        text = '\n'.join(chunk for chunk in chunks if chunk)
        text = text if len(text) < 400 else text[:400]
        self.context = text
        return text


def test_backend():
    # For Testing purposes only

    obj = ASL_Translator()
    urls, similar_translations, original_phrases = obj.access_map(
        ["Magnetic", "Electrochemistry", "sfjsahfjdkafhkasdlfh", "Global", "Warming", "Global", "Pizza", "Warming",
         "Clients"])

    # urls, wordBank = accessMap(['magnetic', 'electrochemistry', 'medicinal'])

    print(urls)
    print('-' * 15)
    print(similar_translations)
    print('-' * 15)
    print(original_phrases)

if __name__ == '__main__':
    test_backend()
