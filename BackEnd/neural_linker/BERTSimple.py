
from datasets import Dataset
from transformers import AutoTokenizer
from transformers import AutoModelForSequenceClassification, TrainingArguments, Trainer
from transformers import DataCollatorWithPadding
import pandas as pd

model_type = "prajjwal1/bert-tiny"

"""
We had plans for an intricate 2-stage model
but that didn't work as well as a simple single-pass model due to me (Alex) not really
getting what the deeptype framework was about.
"""


def preprocess_function(data):
    """
    Simple preprocess function to tokenize the data provided
    :param data: data to be tokenized
    """
    tokenizer = AutoTokenizer.from_pretrained(model_type, model_max_length=512, truncation=True)
    return tokenizer(data["full_input"], truncation=True)


class BertSimple:
    def __init__(self, training_data, label_file):
        """
        Prepare the class which can train the BERT model with the data provided.
        :param training_data: data to train the model with
        :param label_file: file containing all the labels that we will be training for
        """
        data = pd.read_csv(training_data)
        labels = sorted(pd.read_csv(label_file)["Wikipedia link"])

        # prepare the tokenizer and model
        self.tokenizer = AutoTokenizer.from_pretrained(model_type, model_max_length=512, truncation=True)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_type,
                                                                        problem_type="multi_label_classification",
                                                                        num_labels=len(labels))

        self.trainer = None
        self.build_model(data, labels)

    def simple_one_hot(self, index, length):
        """
        A very simple way to produce a one-hot translation of a number
        :param index: The index by which the 1 should be placed
        :param length: length of the list to be created
        """
        out = [0.0] * length
        out[index] = 1.0
        return out

    def build_model(self, data, labels):
        """
        Build a model based on the data and labels given
        :param data:
        :param labels: an alphabetized list of labels that could show up in the data
        """
        # invert the dict for the purposes of encoding labels
        labels_dict = {j: i for i, j in enumerate(labels)}
        # Add some contextless data due to the search bar
        new_data = data.copy()
        new_data["Context"] = data["Context"].apply(lambda x: "")
        data = pd.concat([data, new_data], axis=0)

        # Preprocess data for use
        data["full_input"] = data[["Anchor", "Context"]].apply(lambda x: f"{x[1]} -- the word {x[0]} refers to what?", axis=1)
        data["label"] = data["Title"].apply(lambda x: self.simple_one_hot(labels_dict[x], len(labels)))

        # shuffle samples
        data = data.sample(len(data))[["full_input", "label"]]

        partitions = len(data) // 100000 + 1
        partition_size = len(data) // partitions

        for i in range(partitions):
            # subset the data for each partition
            subset = data[i * partition_size:(i + 1) * partition_size]
            train, test = subset[:int(len(subset) * .8)], subset[int(len(subset) * .8):]
            print(train.head(20))

            # Tokenize data
            train = Dataset.from_pandas(train)
            train = train.map(preprocess_function, batched=True)
            test = Dataset.from_pandas(test)
            test = test.map(preprocess_function, batched=True)

            # Train the model
            print("finished tokenizing, now training model.")
            training_args = TrainingArguments(
                output_dir="./results",
                evaluation_strategy="epoch",
                learning_rate=5e-5,
                per_device_train_batch_size=16,
                per_device_eval_batch_size=16,
                num_train_epochs=3,
                weight_decay=0.01,
            )

            self.trainer = Trainer(
                model=self.model,
                args=training_args,
                train_dataset=train,
                eval_dataset=test,
                tokenizer=self.tokenizer,
                data_collator=DataCollatorWithPadding(tokenizer=self.tokenizer),
            )
            self.trainer.train()

        # save for later use!
        self.trainer.save_model("BERTSimple")


if __name__ == "__main__":
    model = BertSimple("DataCompaction/Datasets/backlink_dataset.csv",
                       "DataCompaction/Datasets/word_to_wikipedia.csv")
