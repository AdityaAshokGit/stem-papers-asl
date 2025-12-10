How to Install English to ASL for STEM words extension:

1. pip install all necessary packages. (Refer to requirements.txt)
2. On Google Chrome, click on the Extensions icon and click "Manage Extensions."
3. Click the button that says "Load Unpacked." When prompted for a folder, select the folder named "FrontEnd."
4. The extension should now be installed on Chrome.

How to Use English to ASL for STEM words extension:

* Run the python file "app.py" and make sure it stays running while you want to use the app.

(Note that as the dataset is currently limited to around 2.4k words, it is not compatible with
 every STEM word at this time. Microsoft hopes to expand upon the dataset more in the future, but
 for now, this is a limitation of our project that we cannot help.)

* The extension can be used in three ways:
  * While on a web page that uses HTML, highlight a word or phrase and click on the Extensions button.
    Select the extension from your list of extensions and the word should automatically be
    translated for you in a popup.
  * On any page, click on the Extensions button and choose the extension. Search the desired
    word or phrase in the provided search bar.
  * While on any page that uses HTML or any PDF, highlight a word or phrase and then right-click
    on the highlighted word or phrase. Click on the option that says ASL STEM, and a new tab will
    open with the desired result. (Due to the way that Chrome Extensions work, popups cannot take text
    input from PDFs. This is yet another limitation that we could not help. We decided to keep the original
    popup design because in the circumstances where it does work, it would be most convenient for our user.)