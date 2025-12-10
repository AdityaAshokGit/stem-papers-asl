
import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import balanced_accuracy_score
import pickle

"""
So you've trained a large NLP model to recognize categories using the FirstPass.py file
Now it can categorize things well, but you want it to link entities
This file is to create a model that can produce a tree to link categories
to actual entities, if the entity space is truly gigantic, or has little 
data on an individual basis. This class remains incomplete because 
4000 is not actually that gigantic and STEM terminology is rich on wikipedia...
"""


class FinalDetermineTest:
    def __init__(self, categories_file, data_file):
        """
        The class needs a file describing all the categories it is dealing with and
        a data file to train the model on.
        :param categories_file: the file describing all the categories of interest
        :param data_file: labelled one-hot representations of various entities
            that will get linked, probably made by FirstPass.py
        """
        self.categories = sorted(list(pd.read_csv(categories_file)["Categories"]))
        self.data = self.preprocess(pd.read_csv(data_file))

    def preprocess(self, data):
        """
        Preprocesses the data by converting the one-hot representations as lists into
        panads columns for sklearn.
        :param data: data to be preprocessed as described
        :returns: data, preprocessed
        """
        for i, cat in enumerate(self.categories):
            data[cat] = [float(j[1:-1].split(',')[i]) for j in data["predictions"]]
        data = data.drop(columns=["predictions", "Unnamed: 0"])
        print(data.head())
        return data

    def reduce_categories(self, n_cats):
        """
        The idea was that CategoryCompaction.py would build a tree-like structure of
        a large number of categories using entropy * predictability. Well,
        turns out estimating how easy it is to predict various categories is slow,
        and that was time we did not have :(.

        This would take that large number of categories and reduce it down to something
        that a weak computer could predict using a BERT model in a reasonable time span.
        This would iteratively remove the least information-dense category until it
        is at the desired amount, using data predicted by a BERT model.

        :param n_cats: number of categories to reduce to
        :returns: list of the (hopefully) n most information-dense categories.
        """
        # This will be the categories we're using
        current_categories = self.categories[:]

        # keep eliminating a category until we're at the right number of categories!
        while len(current_categories) > n_cats:
            # Set up a dictionary of the form [list of categories] : accuracy on data
            elim_dict = {}
            curr_data = self.data[:]
            curr_data = curr_data[current_categories + ["entity"]]
            # Train a model assuming a given category is dropped
            for i, category in enumerate(current_categories):
                temp_categories = current_categories[:]
                temp_categories.pop(i)
                temp_data = curr_data[:]
                temp_data = temp_data.drop(columns=[category])

                elim_dict[tuple(temp_categories)] = self.train_tree(temp_data)

            current_categories = list(max(elim_dict.items(), key=lambda x: x[1])[0])

        return current_categories

    def train_tree(self, data, save=False):
        """
        Trains a decision tree in scikit learn based on the data provided
        :param data: data to train the tree with
        :param save: whether or not to save the trained model to a pickle file
        :returns: accuracy achieved with the model.
        """
        # Split the data into the entities and the categories they were predicted
        # to be part of
        X = data.drop(columns=["entity"])
        y = data["entity"]
        # split the data as usual
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size = 0.2, random_state = 42)
        # Fit the tree
        clf = DecisionTreeClassifier(max_depth=8)
        clf.fit(X_train, y_train)
        # And get the accuracy
        preds = clf.predict(X_test)
        acc = balanced_accuracy_score(preds, y_test)
        print(acc)

        if save:
            filename = 'second_pass.pkl'
            pickle.dump(clf, open(filename, 'wb'))

        return acc