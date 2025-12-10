from datasets import Dataset
from transformers import AutoTokenizer
from transformers import AutoModelForSequenceClassification, TrainingArguments, Trainer
from transformers import DataCollatorWithPadding
import pandas as pd

model_type = "prajjwal1/bert-tiny"

"""
So the original idea was that we would have a first pass model to label the word's categories
which would be passed onto a decision tree trained on how the model labeled various categories
The thing was, that works best on a gigantic number of entities and each entity having sparse data
Neither is particularly true for our dataset, and the extra training clock cycles would be
unnecessary. Here's the code anyways
"""


def preprocess_function(data):
    """
    This is a basic function to take input data and tokenize it using the model
    specified.
    :param data: data to tokenize
    :returns: tokenized data.
    """
    tokenizer = AutoTokenizer.from_pretrained(model_type, model_max_length=512, truncation=True)
    return tokenizer(data["full_input"], truncation=True)


class FirstPassModel:
    def __init__(self, data):
        """
        Initialize the first pass model with the data to train the model on
        :param data: data to train the first pass model on.
        """
        data = pd.read_csv(data)
        self.tokenizer = AutoTokenizer.from_pretrained(model_type, model_max_length=512, truncation=True)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_type,
                                                                        problem_type="multi_label_classification",
                                                                        num_labels=len(data["Label"][0][1:-1].split(',')))

        self.trainer = None
        self.build_model(data)

    def build_dataset(self, data, output_data_name):
        """
        Builds a dataset from the model to train a second pass model on
        :param data: data to run the model on and produce the predicted output
        :param output_data_name: name of the file to save the second pass training
            model to
        """
        data = pd.read_csv(data)
        # Most important data: the anchor text, which is the link text, while
        # Title is the article referred to by the link itself
        # The context is the first 400 characters off the page.
        data = data[["Anchor", "Context", "Title"]]
        output_data = pd.DataFrame()
        output_data["entity"] = data["Title"]
        print(output_data.head())
        # process data into a single input string to be tokenized by a BERT model
        data["full_input"] = data[["Anchor", "Context"]].apply(lambda x: f"{x[1]} -- the word {x[0]} belongs in which categories?", axis = 1)

        # convert to an easy to use data source for huggingface
        in_data = Dataset.from_pandas(data[["full_input"]])
        in_data = in_data.map(preprocess_function, batched=True)
        predictions = self.trainer.predict(in_data)
        output_data["predictions"] = [list(i) for i in predictions.predictions]

        output_data.to_csv(output_data_name)

    def build_model(self, data):
        """
        Build a category detection model using huggingface and the data provided
        :param data: Data to train the model on.
        """
        # Preprocess to a single string to train model with.
        data["full_input"] = data[["Title", "Context"]].apply(lambda x: f"{x[1]} -- the word {x[0]} belongs in which categories?", axis=1)
        # Convert the label from string to a one-hot list
        data["label"] = data["Label"].apply(lambda x: [float(i) for i in x[1:-1].split(',')])

        # randomize the data test and train split
        data = data.sample(len(data))[["full_input", "label"]]
        train, test = data[:int(len(data) * .8)], data[int(len(data) * .8):]
        print(test.head(20))

        # Tokenize the data
        train = Dataset.from_pandas(train)
        train = train.map(preprocess_function, batched=True)
        test = Dataset.from_pandas(test)
        test = test.map(preprocess_function, batched=True)
        print("finished tokenizing, now training model.")

        # Set up the trainer for the model
        training_args = TrainingArguments(
            output_dir="./results",
            evaluation_strategy="epoch",
            learning_rate=5e-5,
            per_device_train_batch_size=32,
            per_device_eval_batch_size=32,
            num_train_epochs=1,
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
        # Train and save!
        self.trainer.train()
        self.trainer.save_model("BERTfirstpass")


if __name__ == "__main__":
    model = FirstPassModel("small_dataset_test.csv")
    model.build_dataset("large_dataset.csv", "test_first_pass.csv")