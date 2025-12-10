document.addEventListener('DOMContentLoaded', function() {
    var checkPageButton = document.getElementById('checkPage');
    if(checkPageButton){
        checkPageButton.addEventListener('click', function() {
        chrome.tabs.getSelected(null, function(tab) {
            d = document;
            window.open('https://www.google.com/search?q=Zulqadar Idrishi', 'blank');
        });
        }, false);
    }
}, false);

// Onclick Eventlistener for lookup button
document.addEventListener('DOMContentLoaded', function () {
    // the translate button in HTML
    var button = document.getElementById("button");

    // event listener for the lookup button on click
    button.addEventListener("click", function(event){
        // user's input
        var input;

        // chrome function to get user's selected input
        chrome.tabs.executeScript( {
            code: "window.getSelection().toString();"
        }, function(selection) {
            var searchBar = document.getElementById("search-bar");
            // check if the lookup method is used through search bar, right-click in PDF \
            // or highlighting in HTML
            if(searchBar.value.length === 0 && typeof(window.opener?.userinput?.length) == 'undefined') {
                input = selection[0];
            } else if (typeof(window.opener?.userinput?.length) != 'undefined') {
                input = window.opener.userinput;
                window.opener.userinput = null;
            } else {
                input = searchBar.value;
                searchBar.value = '';
            }

            // if the input is empty, do nothing and return
            if(input.length === 0) {
                return;
            }

            // query to get the webpage url to be sent to back end and handles context grabbing
            chrome.tabs.query({active: true, lastFocusedWindow: true}, tabs => {
                // the url of the current webpage
                let url = tabs[0].url;
                // modify the url to be the stored webpage url if it is activate through right-click
                if (typeof(window.opener?.userinputurl?.length) != 'undefined') {
                    url = window.opener.userinputurl;
                }

                // ajax function call to communicate with the back end through Flask
                // result is stored in the var resp
                var resp = $.ajax({
                    url: "http://127.0.0.1:8080/processinput",
                    type: "POST",
                    contentType: "application/json;charset=UTF-8",
                    dataType: "json",
                    data: JSON.stringify({html_data: input, html_url: url}),
                    global: false,
                    async:false,
                    success: function(response) {
                        console.log(response);
                        return response;
                    },
                }).responseText;

                // parse the json result returned by the back end
                var json = JSON.parse(resp);
                var urls = json["data"];
                var suggestions = json["suggestions"];
                var original_phrases = json["original_phrases"]

                // placeholder in HTML display result
                var placeholder = document.getElementById("videos")
                placeholder.innerHTML = "";

                // title bar for the lookup with styles
                var text = document.createElement('p');
                text.innerText = "Lookup Videos: ";
                text.style = "color:white; font-family:'Courier New', Courier, monospace; font-size:5vw;";
                placeholder.appendChild(text);
                placeholder.appendChild(document.createElement('hr'));

                // loop through the returned urls and display the result/video
                for(let i = 0; i < urls.length; i++) {
                    // create elements for the words and videos and insert into HTML
                    var term = document.createElement('p');
                    term.innerText = urls[i][0].charAt(0).toUpperCase() + urls[i][0].slice(1);
                    term.style = "color:white; font-family:'Courier New', Courier, monospace; font-size:5vw;";
                    placeholder.appendChild(term);

                    // identify and handles result for videos embedding or search result displaying
                    if (urls[i][1].includes("embed")) {
                        // create and insert iframe element to embed videos
                        var iframe = document.createElement('iframe');
                        placeholder.appendChild(iframe);
                        iframe.src = urls[i][1];
                    } else if (urls[i][1].includes("results?search")) {
                        // create and insert text element to display search result
                        // display search result message
                        var a = document.createElement('a');
                        placeholder.appendChild(a);
                        a.innerText = "No matches found for " + urls[i][0].charAt(0).toUpperCase() + urls[i][0].slice(1);
                        a.style = "color:white; font-family:'Courier New', Courier, monospace; font-size:3vw;";

                        // line break between content for UI purpose
                        placeholder.appendChild(document.createElement('br'));

                        // display clickable text to the search result url
                        var b = document.createElement('a');
                        placeholder.appendChild(b);
                        b.innerText = "Click here for YouTube search results";
                        b.href = urls[i][1];
                        b.target = "_blank";
                        b.style = "color:white; font-family:'Courier New', Courier, monospace; font-size:3vw;";
                    }
                    // line break between content for UI purpose
                    placeholder.appendChild(document.createElement('br'));
                    placeholder.appendChild(document.createElement('br'));
                }

                // loop through the returned word bank suggestion and display them
                for(let i = 0; i < urls.length; i++) {
                    // display if similar word bank exist (determined by threshold at the back end)
                    if(suggestions[original_phrases[i]][0].length !== 0) {
                        // title bar for the similar word bank with styles
                        var keyword = document.createElement('p');
                        keyword.innerText = "Similar Words for " + original_phrases[i].charAt(0).toUpperCase() + original_phrases[i].slice(1);
                        keyword.style = "color:white; font-family:'Courier New', Courier, monospace; font-size:5vw;";
                        placeholder.appendChild(document.createElement('hr'));
                        placeholder.appendChild(keyword);
                        placeholder.appendChild(document.createElement('hr'));

                        // display the similar word in text with embeded video
                        for (var j = 0; j < suggestions[original_phrases[i]][0].length; j++) {
                            // similar word in text
                            var word = document.createElement('p');
                            word.innerText = suggestions[original_phrases[i]][0][j][0].charAt(0).toUpperCase() + suggestions[original_phrases[i]][0][j][0].slice(1);
                            word.style = "color:white; font-family:'Courier New', Courier, monospace; font-size:3vw;";
                            placeholder.appendChild(word);

                            // similar word video embedding
                            var sim_word_vid = document.createElement('iframe');
                            placeholder.appendChild(sim_word_vid);
                            sim_word_vid.src = suggestions[original_phrases[i]][0][j][1];

                            // line break between content for UI purpose
                            placeholder.appendChild(document.createElement('br'));
                        }
                    }
                }
                // thematic break between content for UI purpose
                placeholder.appendChild(document.createElement('hr'));
            });
        });
    });

    // automatically lookup the input word and populate on the screen
    button.click();
});
