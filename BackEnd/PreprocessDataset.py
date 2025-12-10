import json
import spacy
import collections
from collections import OrderedDict

# abbreviations to the words
abbreviations = ["ibm", "ipsec", "hci", "wep", "dna", "ssl", "gbps", "san", "emf", "3' end", "dmz", "fao",
                 "pc", "c-bore", "c-sink", "i/o", "lox", "ssh", "dn", "ii", "dim", "b", "o2", "!"]

# stop words from the "en_core_web_lg" dataset
stopwords = spacy.load("en_core_web_lg").Defaults.stop_words

def remove_character(ch: str, key: str) -> str:
    """
    remove the special character from the string
    :param ch: special character to be removed
    :param key: word to remove special character
    :return: string
    """

    pos = key.index(ch)
    return key[0:pos] + key[pos + 1:len(key)]

def remove_stopword(list_of_words: list) -> str:
    """
    remove stopwords in dataset key
    :param list_of_word: word to remove stopword
    :return: string
    """

    temp = list()

    for word in list_of_words:
        # Removing stopwords
        if word not in stopwords:
            temp.append(word)

    return " ".join(temp).strip()

def process_key(temp: list) -> list:
    """
    process the key to accommodate our pre processed words
    :param temp: list of word to be processed
    :return: string
    """

    processed_list = list()

    for tup in temp:
        # handles parentheses
        if "(" in tup[0]:
            pos = tup[0].index("(")
            # handles the key with no extra info
            if tup[0] == "(dia)":
                processed_list.append((tup[0][1:len(tup[0]) - 1], tup[1]))
            # add adjective to the front for specific words
            elif "constructive" in tup[0] or "destructive" in tup[0] or "cellular" in tup[0] or "animal" in tup[0]\
                    or "medical" in tup[0] or "bacteria" in tup[0] or "microscope" in tup[0] or "fish" in tup[0]\
                    or "swimming" in tup[0] or "sexual" in tup[0] or "air" in tup[0] or "code" in tup[0]\
                    or "electron" in tup[0] or "splice" in tup[0] or "heart" in tup[0] or "os x" in tup[0]:
                key = tup[0][pos + 1: tup[0].index(")")] + " " + tup[0][0:pos]
                processed_list.append((key, tup[1]))
            # handles parentheses at the beginning
            elif pos == 0:
                key1 = tup[0][pos + 1:tup[0].index(")")].strip()
                key2 = tup[0][tup[0].index(")") + 2: len(tup[0])].strip()
                if key1 in abbreviations or key2 in abbreviations:
                    processed_list.append((key1, tup[1]))
                    processed_list.append((key2, tup[1]))
                else:
                    processed_list.append(((key1 + " " + key2),tup[1]))
            # handles parentheses not at the beginning
            else:
                key1 = tup[0][0:pos - 1].strip()
                key2 = tup[0][pos + 1: tup[0].index(")")].strip()
                processed_list.append((key1, tup[1]))
                if key1 in abbreviations or key2 in abbreviations:
                    processed_list.append((key1, tup[1]))
                    processed_list.append((key2, tup[1]))
                else:
                    processed_list.append(((key1 + " " + key2), tup[1]))
        # handles hash
        elif '-' in tup[0]:
            count = [i for i, letter in enumerate(tup[0]) if letter == "-"]
            key = tup[0]
            for value in count:
                pos = key.index('-')
                if key[pos + 1] == " ":
                    key = key[0:pos - 1] + key[pos + 1:len(key)]
                else:
                    key = key[0:pos] + " " + key[pos + 1:len(key)]
            processed_list.append((key, tup[1]))
        # handles ampersand or percentage sign
        elif '&' in tup[0] or '%' in tup[0]:
            pos = tup[0].index('&')
            key = tup[0][0:pos - 1] + tup[0][pos + 1:len(tup[0])]
            processed_list.append((key, tup[1]))
        # handles colon
        elif ':' in tup[0]:
            key = remove_character(':', tup[0])
            processed_list.append((key, tup[1]))
        # handles apostrophe
        elif "'" in tup[0]:
            key = remove_character("'", tup[0])
            processed_list.append((key, tup[1]))
        # handles exclamation mark
        elif "!" in tup[0]:
            key = remove_character('!', tup[0])
            processed_list.append((key, tup[1]))
        # handles quotation mark
        elif '"' in tup[0]:
            key = remove_character('"', tup[0])
            processed_list.append((key, tup[1]))
        # handles comma
        elif ',' in tup[0]:
            key = remove_character(',', tup[0])
            processed_list.append((key, tup[1]))
        # handles slash
        elif '/' in tup[0]:
            key = remove_character('/', tup[0])
            processed_list.append((key, tup[1]))
        # handles period
        elif '.' in tup[0]:
            key = remove_character('.', tup[0])
            processed_list.append((key, tup[1]))
        # put the ones without special characters back
        else:
            processed_list.append(tup)

        # remove stopwords in the key
        pos = len(processed_list) - 1
        data = processed_list[pos]
        new_key = remove_stopword(data[0].strip().split())
        processed_list[pos] = (new_key, data[1])

    return processed_list

if __name__ == '__main__':
    # Loading ASL_PAGE_TITLE_TO_YOUTUBE_URL_DATA data stored as JSON file
    # Data sorted from the longest phrases to the shortest while storing
    with open('ASL_PAGE_TITLE_TO_YOUTUBE_URL_DATA.json', 'r') as openfile:
        TITLE_TO_URL_MAP = json.load(openfile, object_pairs_hook=OrderedDict)

    # Create a temporary copy of the data in a list and process the list
    temp = list(TITLE_TO_URL_MAP.items())
    processed_list = process_key(temp)
    processed_list.sort(key=lambda x: len(x[0]), reverse=True)

    # Clean up the old data and put in the new data to the JSON file
    TITLE_TO_URL_MAP.clear()
    TITLE_TO_URL_MAP = collections.OrderedDict(processed_list)

    # Write the new data into a JSON file
    with open("PREPROCESSED_ASL_PAGE_TITLE_TO_YOUTUBE_URL_DATA.json", "w") as outfile:
        json.dump(TITLE_TO_URL_MAP, outfile, indent=2)
