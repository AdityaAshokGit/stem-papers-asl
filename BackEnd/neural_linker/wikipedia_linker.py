
import urllib.request
from bs4 import BeautifulSoup
from bs4.element import Comment
from collections import OrderedDict
import time
import json
from thefuzz import process
import re
import string

class WikipediaLinker:
    """
    Constructor.
    """
    def __init__(self):
        # where we are searching, more or less
        self.search_string = "https://aslstem.cs.washington.edu/term/"
        # list of terms that could not be automatically linked.
        self.manual_list = []
        # dataset we're working with
        with open('../WORD_TO_ASLFORUM_URL_DATA.json', 'r') as openfile:
            self.map = json.load(openfile, object_pairs_hook=OrderedDict)



    """
    Checks if the tag is metatext or visible text.
    :returns: if the text is visible
    """
    def tag_visible(element):
        if element.parent.name in ['style', 'script', 'head', 'title', 'meta', '[document]']:
            return False
        if isinstance(element, Comment):
            return False
        return True

    """
    Takes a database term, and then get the definition from asl stem forum.
    :returns: string definition of the given term, empty if it can't be found.
    """
    def get_definition(self, url):
        # time.sleep(.5)
        # url = string.capwords(self.search_string + term.strip().replace(" ", "%20"))
        try:
            request = urllib.request.urlopen(url).read()
        except urllib.error.HTTPError:
            print(url)
            self.manual_list.append(term)
            return ""
        soup = BeautifulSoup(request, 'html.parser')
        texts = soup.findAll(text=True)
        found_definition = False
        for text in texts:
            if found_definition:
                return text
            elif text == "Definition":
                found_definition = True

    """
    Call get_definition on every word in the dataset.
    :returns: Nothing, it writes the words and definitions in pairs to a JSON file.
    """
    def get_definitions(self):
        number = 0
        with open("../WORD_TO_DEFINITION_DATA.json") as outfile:
            current_dict = json.load(outfile)
        for key in self.map.keys():
            if number % 100 == 0:
                print(f"{number / len(self.map) * 100}% done")

            definition = self.get_definition(self.map[key])
            if definition and definition.strip() != ".":
                current_dict[key] = definition

                with open("../WORD_TO_DEFINITION_DATA.json", "w") as json_file:
                    json.dump(current_dict, json_file, indent=2)

            number += 1

    """
    Performs a DFS on the ASL STEM website to get the YouTube video on every page that has one
    :returns: Nothing, the pairs of words and video links are written to a JSON file.
    """
    def DFS_BS4(self, queue):
        original_list = ["https://aslstem.cs.washington.edu/term/Medicine",
                         "https://aslstem.cs.washington.edu/term/Engineering",
                         "https://aslstem.cs.washington.edu/term/Mathematics",
                         "https://aslstem.cs.washington.edu/term/General%20STEM%20Terminology",
                         "https://aslstem.cs.washington.edu/term/Technology",
                         "https://aslstem.cs.washington.edu/term/Science"]
        if not queue:
            queue = queue + original_list

        with open("../WORD_TO_ASLFORUM_URL_DATA.json") as outfile:
            current_dict = json.load(outfile)
        with open("../Visited.json") as current_visited:
            visited = set(json.load(current_visited) + original_list)
        while queue:
            link = queue.pop()
            with open("../Queue.json", "w") as queue_json:
                json.dump(queue, queue_json, indent=2)
            try:
                html = urllib.request.urlopen(link)
                soup = BeautifulSoup(html, "lxml")

                links = soup.find_all('a', href=True)
                youtube_link = soup.find('iframe').get('src').replace("embed/", "watch?v=")

                if youtube_link and youtube_link != "https://www.youtube.com/watch?v=":
                    title = link[39:].replace("%20", " ")
                    # Leaving the in-class dictionary used to get definitions
                    # as case sensitive, the json file will be lowercase.
                    current_dict[title] = link

                    with open("../WORD_TO_ASLFORUM_URL_DATA.json", "w") as json_file:
                        json.dump(current_dict, json_file, indent=2)

                for current_link in links:
                    link_str = "https://aslstem.cs.washington.edu" + current_link.get('href')
                    if link_str not in visited and "term" in link_str:
                        queue.append(link_str)
                        visited.add(link_str)
                        
                        with open("../Queue.json", "w") as queue_json:
                            json.dump(queue, queue_json, indent=2)
                        
                        with open("../Visited.json", "w") as visited_json:
                            json.dump(list(visited), visited_json, indent=2)

            except urllib.error.HTTPError or urllib.error.URLError:
                print("500 error encountered")
                continue
                
def main():
    linker = WikipediaLinker()
    with open("../Queue.json") as queue_file:
        queue = json.load(queue_file)
    #linker.DFS_BS4(queue)
    linker.get_definitions()
    print(len(linker.manual_list))
    print(len(linker.manual_list) / len(linker.map))
    print(linker.wikipedia_map)


if __name__ == "__main__":
    main()

