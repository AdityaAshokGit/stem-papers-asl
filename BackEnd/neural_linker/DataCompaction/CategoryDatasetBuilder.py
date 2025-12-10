

import xml.etree.ElementTree as etree
import pandas as pd
import re
import time

"""
Processes the tag to be more readable to code
:param t: tag
:return: cleaned tag
"""
def strip_tag_name(t):
    idx = k = t.rfind("}")
    if idx != -1:
        t = t[idx + 1:]
    return t


"""
Tight deadline? Impatient? The wikipedia api is far too slow for gigantic NLP
tasks like the one at hand. As a result, you can use this to rapidly gather
data from wikidumps. This class relies on the following wikidump:
https://dumps.wikimedia.org/enwiki/latest/enwiki-latest-pages-articles.xml
It's gigantic at around 20 gigs compressed, 80 gigs uncompressed
"""


class CategoryDatasetBuilderMini:
    def __init__(self, xml_location, category_list_location):
        """
        Have the class know what categories it's looking for and where
        to find the wikimedia dump

        :param xml_location: Where to find the XML wikidump
        :param category_list_location: Where the selected category list is
        """
        self.tree_location = xml_location
        self.category_list = sorted(list(pd.read_csv(category_list_location)["Categories"]))

    def build_label_dataset(self, output_location):
        """
        Build a dataset to train a model to recognize the selected categories and saves it to
        a selected csv
        Goes over all wikipeda articles, pulls the article title and the categories it belongs to
        Then creates a dataset line of
        Title: Title of the article
        Context: first 400 characters of the article
        Label: one-hot representation of the article's membership of
            various categories.
        :param output_location: Where to output the dataset created
        """
        # Progress variables
        start = time.time()
        total_count = 0
        step_count = 10000
        tree_size = 2500000

        # output dataset preparing
        output_columns = ["Title", "Context", "Label"] + self.category_list
        output_dataset = pd.DataFrame(columns=output_columns)

        # Iterate over the wikipedia whole tree
        for event, elem in etree.iterparse(self.tree_location, events=('start', 'end')):
            # tag name
            tname = strip_tag_name(elem.tag)
            # Process a start node
            if event == 'start':
                if tname == 'page':
                    title = ''

            else:
                # Get the title
                if tname == 'title':
                    title = elem.text
                # Get the text of the page
                elif tname == 'text':
                    text = elem.text
                # We are at the end of a page.
                elif tname == 'page':
                    total_count += 1
                    # If we hit the step count, show progress.
                    if total_count % step_count == 0:
                        start = self.show_progress(total_count, output_dataset,
                                                   start, tree_size, step_count)
                    if text is None:
                        continue
                    if "#REDIRECT" in text:
                        continue

                    # process the page with the information gathered.
                    output_dataset = self.process_page(text, output_dataset, title)

                elem.clear()
        # save the data used
        output_dataset.to_csv(output_location)

    def show_progress(self, total_count, output_dataset, start, tree_size, step_count):
        """
        Shows how far into the tree we have gone.
        :param total_count: How far we have gone into the tree
        :param output_dataset: Dataset we have been creating
        :param start: Time when the step started
        :param tree_size: size of the entire tree
        :param step_count: Number of iterations in a step
        :returns: start time of next step.
        """
        end = time.time()
        print(f"hit total count: {total_count} dataframe len: {len(output_dataset)}")
        print(f"elapsed: {end - start}, time to end: {(end - start) * (tree_size - total_count) / step_count}")
        return time.time()

    def process_page(self, text, output_dataset, title):
        """
        Add the page to the database
        Extract the categories of the page and assign a one hot label of the
        previously provided categories
        """
        label = []

        # Extract categories
        categories = set(re.findall(r"\[\[(Category:.*)\]\]", text))
        # Make 1-hot
        for category in self.category_list:
            label.append(1 if category in categories else 0)
        # Truncate context if necessary
        context = text if len(text) < 400 else text[:400]

        # Add the output dataset.
        new_line = {"Title": title, "Context": context, "Label": label}
        new_line.update({self.category_list[i]: label[i] for i, value in enumerate(label)})
        return output_dataset.append(new_line, ignore_index=True)

    def get_categories(self, article_list, output_location):
        """
        Believe it or not, it's much faster to go over the XML file, in its entirity,
        than use the API. This takes a list of articles and produces a dataset of the articles,
        and a list of categories they belong to.

        :param article_list: Where to find the list of articles to make category data for.
        :param output_location: Where to save the CSV created.
        """
        # Progress variables
        start = time.time()
        total_count = 0
        step_count = 10000
        tree_size = 2500000

        # prep the output variables
        titles = set(pd.read_csv(article_list)["Wikipedia link"])
        not_found = titles
        output_columns = ["article", "categories"]
        output_dataset = pd.DataFrame(columns=output_columns)
        output_dataset.to_csv(output_location)

        # Iterate over the whole tree
        context = etree.iterparse(self.tree_location, events=('start', 'end'))
        for event, elem in context:
            tname = strip_tag_name(elem.tag)
            if event == 'start':
                if tname == 'page':
                    title = ''

            else:
                # Extract the relevent data.
                if tname == 'title':
                    title = elem.text
                elif tname == 'text':
                    text = elem.text
                elif tname == 'page':
                    total_count += 1
                    # print the progress made so far
                    if total_count % step_count == 0:
                        start = self.show_progress(total_count, output_dataset,
                                                   start, tree_size, step_count)
                    if text is None:
                        continue

                    # Get the categories if it's in the dataset
                    if title in titles:
                        output_dataset = self.process_category_data(text, title, not_found, output_dataset)
                elem.clear()

        output_dataset.to_csv(output_location)
        print(f"could not find: {not_found}")

    def process_category_data(self, text, title, not_found, output_dataset):
        """
        Given the text of a wikipedia page, extracts the title and then the categories associated with it
        and adds it to the dataset
        :param text: text of the wikipedia article
        :param title: title of the article
        :param not_found: set of variables that have yet to be found in the data
        :param output_dataset: the dataset to add the data to.
        :returns: the dataset with the appended line.
        """
        categories = set(re.findall(r"\[\[(Category:.*)\]\]", text))
        not_found.remove(title)

        new_line = {"article": title, "categories": categories}
        return output_dataset.append(new_line, ignore_index=True)

    def build_backlink_dataset(self, output_location, title_file):
        """
        Builds a dataset of backlinks. Let's say wikipedia has a link with text "Canada's biggest city"
        and links to the article "Toronto". In this dataset, "Canada's biggest city" is the "Anchor"
        while "Toronto" is the entity. Given a list of article titles, this function looks for all anchors
        for the text provided in the database, and creates a database of them.
        :param output_location: where to place the new file
        :param title_file: where to find the file of all the articles to look for.
        """
        # Progress variables
        start = time.time()
        total_count = 0
        step_count = 10000
        tree_size = 2500000
        titles = list(pd.read_csv(title_file)["Wikipedia link"])
        total_count = 0

        # articles we've yet to find
        unfound = {i for i in titles}

        # prepare the output columns
        output_columns = ["Title", "Context", "Anchor"]
        output_dataset = pd.DataFrame(columns=output_columns)

        for event, elem in etree.iterparse(self.tree_location, events=('start', 'end')):
            tname = strip_tag_name(elem.tag)
            if event == 'start':
                if tname == 'page':
                    title = ''

            else:
                if tname == 'title':
                    title = elem.text
                elif tname == 'text':
                    text = elem.text
                elif tname == 'page':
                    total_count += 1

                    if total_count % step_count == 0:
                        start = self.show_progress(total_count, output_dataset,
                                                   start, tree_size, step_count)

                    if total_count >= 3900000:
                        break

                    if text is None:
                        continue
                    if "#REDIRECT" in text:
                        continue
                    output_dataset = self.process_backlinks(text, unfound, output_dataset, titles)

                elem.clear()

        output_dataset.to_csv(output_location)

    def process_backlinks(self, text, unfound, output_dataset, titles):
        """
        Looks for possible backlinks to the titles provided

        :param text: text of the wikipedia article to look for backlinks in
        :param unfound: Set of titles in the dataset that we haven't found yet
        :param output_dataset: Dataset to output everything to
        :param titles: list of titles to look for
        :return: dataset with new lines including found backlinks
        """
        # Look for all titles in the dataset
        middle_thing = r"|".join([f"(?:{re.escape(i)})" for i in titles])

        # get all the backlinks to the articles we have
        backlinks = re.findall(r"\[\[(" + middle_thing + r")\|(.*)\]\]", text)
        backlinks += re.findall(r"\[(" + middle_thing + r")\]\]", text)
        # There may be many backlinks
        for match in backlinks:
            # If the link is literal
            if isinstance(match, str):
                article = match
                anchor = match
            # If the link has a different anchor text
            else:
                article = match[0]
                anchor = match[1]
            # Make sure we mark the article as found
            if article in unfound:
                unfound.remove(article)

            # Sometimes the regex is weird, this gets rid of extremely long anchor links
            if "]]" in anchor:
                anchor = anchor.split("]]")[0]
            # Truncate context if too long, then add to the dataset.
            context = text if len(text) < 400 else text[:400]
            new_line = {"Title": article, "Context": context, "Anchor": anchor}
            output_dataset = output_dataset.append(new_line, ignore_index=True)
        return output_dataset

