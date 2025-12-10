import json
from collections import OrderedDict

import wikipedia as wiki
import wikipediaapi as wikiapi
import regex as re
import random
import requests
import csv
import pandas as pd

from thefuzz import fuzz
from bs4 import BeautifulSoup

# Loading TITLE_TO_URL data stored as JSON file
# Data sorted from the longest phrases to the shortest while storing
with open('../WORD_TO_DEFINITION_DATA.json', 'r') as openfile:
    TITLE_TO_URL_MAP = json.load(openfile, object_pairs_hook=OrderedDict)

# We can decide whether or not to use/expand upon this later
WORDS_TO_IGNORE = {"User:", "User talk:", "Talk:", "Wikipedia:", "Wikipedia talk:", "Portal:", "Draft:", "Template:",
                   "File:", "Category:", "Cc:", "Template talk:"}

# How similar a string needs to be to
SIMILARITY_THRESHOLD = 80
LINK_SIMILARITY_THRESHOLD = 80


class CSVInfo:
    __slots__ = ['word', 'searchResult', 'hyperlinkText', 'context', 'entity', 'literal', 'inDataset']

    def __init__(self, word, searchResult, hyperlinkText, context, entity, literal, inDataset):
        self.word = word
        self.searchResult = searchResult
        self.hyperlinkText = hyperlinkText
        self.context = context
        self.entity = entity
        self.literal = literal
        self.inDataset = inDataset

    def __str__(self):
        return f"Word: {self.word}\nSearch Result: {self.searchResult}\nHyperlink Text: {self.hyperlinkText}\n" \
               f"Context: {self.context}\nEntity: {self.entity}\nLiteral: {self.literal}\nIn Dataset: {self.inDataset}\n"

    def getInfo(self):
        return {'Word': self.word.encode('utf-8'), 'Search Result': self.searchResult.encode('utf-8'), 'Hyperlink Text': self.hyperlinkText.encode('utf-8'),
                'Context': self.context.encode('utf-8'), 'Entity': self.entity.encode('utf-8'),
                'Literal': self.literal, 'In Dataset': self.inDataset}


"""
Finds the top search results for the string input.
:param searchStr: The string to return search results for.
:return: A list of the search results for the given string.
"""
def topWikipediaSearchResults(searchStr):
    # A list of information going into each row of the CSV file.
    csvInfoList = []

    searchResults = wiki.search(searchStr)
    if not len(searchResults) == 0:
        searchResult = searchResults[0]

        simlarityRatio, similarEnough = findSimilarityRatio(searchStr, searchResult)

        myWiki = wikiapi.Wikipedia('en')
        page = myWiki.page(searchResult)
        try:
            randomBacklinkKeys = createRandomBacklinkKeys(page)

            urlBase = "https://en.wikipedia.org/wiki/"

            # Parse HTML to get the text surrounding these backlinks. For why we
            # do this, see the comment near foundContexts in this loop.
            for backlinkKey in randomBacklinkKeys:
                url = urlBase + backlinkKey.replace(' ', '_')
                htmlText = requests.get(url).text
                soup = BeautifulSoup(htmlText, 'html.parser')
                urlToFind = "/wiki/" + searchResult.replace(" ", "_")
                for link in soup.find_all('a'):
                    href = link.get('href')

                    if type(href) is not type(None) and urlToFind == link.get('href'):
                        page = myWiki.page(backlinkKey)

                        # Find every context that the text the link is embedded in occurs in Python. This grabs text
                        # surrounding This text as well, giving us more context
                        foundContexts = re.findall(r"([^.]*?" + re.escape(link.text) + "[^.]*\.)", page.text)

                        # Create CSV info objects for all of these contexts
                        csvInfoList += createCSVObjects(searchStr, searchResult, foundContexts, similarEnough, link)

        # Occurs when there are no backlinks to be found
        except json.decoder.JSONDecodeError as e:
            print(f"{repr(e)}\n\n")


    return csvInfoList


"""
Finds the similarity ratio between two strings
:param searchStr: The string inputted to the initial search function
:param searchResult: The name of the top resulting article when wikipedia is searched
:param link: The link to the article (optional)
:return: The ratio of the similarity between the strings and whether or not the threshold is met
"""
def findSimilarityRatio(searchStr, searchResult, link = None):
    print(f"Search string: {searchStr}\nSearch results: {searchResult}\n")
    similarityRatio = fuzz.ratio(searchStr.lower(), searchResult.lower())
    if link is None:
        similarEnough = similarityRatio >= SIMILARITY_THRESHOLD \
                        or searchStr.lower() in searchResult.lower() \
                        or searchResult.lower() in searchStr.lower()
        print(f"Similarity ratio between query and result: {similarityRatio}\nPasses similarity test: {similarEnough}\n\n")
    else:
        similarEnough = similarityRatio >= LINK_SIMILARITY_THRESHOLD
        print(f"Link text: {link.text}\nOriginal Article Title: {searchResult}\n"
              f"Similarity Ratio: {similarityRatio}\n"
              f"Close enough for literal == 1: {similarEnough}\n\n")
    return similarityRatio, similarEnough


"""
Creates a random list of N backlink keys for a given page
:param page: The page to find the backlinks for
:return: A list of N keys to random backlinks
"""
def createRandomBacklinkKeys(page):
    backlinkKeys = [key for key in list(page.backlinks.keys()) if
                    not any(ext in key for ext in WORDS_TO_IGNORE)]
    selectKeys = random.sample(backlinkKeys, min(10, len(backlinkKeys)))
    return selectKeys


"""
Creates CSVInfo objects given a list of contexts links to our desired article are found in
:param searchStr: The string being initially searched for
:param searchResult: The top resulting wikipedia article for searchStr
:param foundContexts: Every context that the text the link is embedded in occurs.
:param similarEnough: Whether or not searchStr and searchResult are similar enough beyond a certain threshold
:param link: The link to the top resulting article
:return: A list of CSV objects for every context passed into foundContexts
"""
def createCSVObjects(searchStr, searchResult, foundContexts, similarEnough, link):
    listToAppend = []

    for context in foundContexts:
        # Clean up the context string
        polishedContext = " ".join(context.strip().replace("\n", " ").split())

        # See if the input string is close enough to a wikipedia article title
        linkRatio, linkTextSimilarEnough = findSimilarityRatio(link.text.lower(), searchResult.lower(), link)

        # Create a new CSVInfo object and append it to our list
        listToAppend.append(CSVInfo(searchStr, searchResult, link.text, polishedContext,
                                   TITLE_TO_URL_MAP[searchStr] if similarEnough \
                                       else "https://www.youtube.com/results?search_query=" +
                                            searchResult.replace(' ', '+') + "+ASL+Translation",
                                   linkTextSimilarEnough, similarEnough))

        # Print information about our new input
        print(listToAppend[-1])

    return listToAppend

def main():
    with open('dataset_tests.csv', 'w', newline='') as csvfile:
        fieldnames = ['Word', 'Search Result', 'Hyperlink Text', 'Context', 'Entity', 'Literal', 'In Dataset']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        caughtUp = False

        for phrase in TITLE_TO_URL_MAP.keys():
            csvInfoList = topWikipediaSearchResults(phrase)
            for row in csvInfoList:
                writer.writerow(row.getInfo())

if __name__ == '__main__':
    main()
