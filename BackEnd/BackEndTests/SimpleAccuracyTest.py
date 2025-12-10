
import csv
from BackEnd import BackEndModel
"""
Simple class for simple tests.

Uses a simple dataset of about 100 randomly chosen words from the dataset,
manually inputted.
"""
class AccTestSimple:
    """
    Creates the object by reading the test file in.
    :param: test_data - which data to test on. Expected to at least take form [word, context, output]
    """
    def __init__(self, test_data):
        reader = csv.reader(open(test_data))
        next(reader)
        # data used to test
        self.data = [row for row in reader]

    """
    Tests the accuracy of the program on single words. 
    :returns: lower 95% confidence interval bound, average, upper 95% CI bound.
    """
    def test_single_words(self):
        # Where the location will go
        x_location = 0
        y_location = 2

        # Filter and partition data
        filtered_list = [row for row in self.data if len(row[0].split()) == 1]
        x = [row[x_location] for row in filtered_list]
        y = [row[y_location] for row in filtered_list]

        # Run the model
        y_predicted = [BackEndModel.accessMap([word])[0][0][1] for word in x]

        results = [actual == predicted for (actual, predicted) in zip(y, y_predicted)]
        average_accuracy = sum(results) / len(results)
        std = (sum([(i - average_accuracy) ** 2 for i in results]) / (len(results) - 1)) ** (1/2)

        return average_accuracy - (2*std), average_accuracy, average_accuracy + (2*std)

def main():
    print(AccTestSimple("simple_tests.csv").test_single_words())

if __name__ == "__main__":
    main()

