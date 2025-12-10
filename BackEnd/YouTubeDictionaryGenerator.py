from gensim.models import Word2Vec
from scrapetube import get_channel
from re import findall

TITLE_TRIM_LIST = ["ntid_lexicon's sign for", "Sign for", "ASL Sign for", "d3urton\'s sign for",]

def getWordToURLMap(channelIds: list):
    titles = []
    titleToURLDictionary = {}

    size = 0

    for channelId in channelIds:
        videos = get_channel(channelId)
        for video in videos:
            title = video['title']['runs'][0]['text']
            if any(TITLE_TRIM_LIST) in title:
                title = findall(r'"([^"]*)"', title)[0]
            titles.append([title])
            titleToURLDictionary[title] = "https://www.youtube.com/watch?v=" + video['videoId']
            size += 1
            print(size)

    return titles, titleToURLDictionary


if __name__ == '__main__':
    # Generates a word to url map
    titles, titlesToURLs = getWordToURLMap(['UC2Vj-VV0d8LN_6rG_DptUkw', 'UC2XsjJndU9fGyWVmpLSSJ6Q', 'UCVFZnYspYKKUhvi_3y8vUkg',
                                     'UC_LNqeJCuxOFZCNyLGbl8YQ'])
    print(f"Titles: {titles}")
    print(f"Titles to URLs: {titlesToURLs}")
