// create a context menu when right clicked
chrome.contextMenus.create({
    "id": "rightclick",
    "title": "ASL for STEM",
    "contexts":["all"],
});


// register a listener for the `onClicked` event
chrome.contextMenus.onClicked.addListener(function(info) {
    // get the selected input
    var input = info.selectionText;

    // query to get the url of the current webpage
    chrome.tabs.query({active: true, lastFocusedWindow: true}, tabs => {
        // the url of the current webpage
        let url = tabs[0].url;

        // open the popup in new tab and pass in necessary information (input + url)
        // to support lookup functionality
        window.open("popup.html");
        window.userinput = input;
        window.userinputurl = url;
    });
});