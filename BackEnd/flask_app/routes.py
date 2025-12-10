from flask import current_app as app, jsonify
from flask import render_template, redirect, request
from BackEnd.BackEndModel import ASL_Translator

import requests

# declare back-end model to be used
ASL_Translator = ASL_Translator()


@app.route('/')
def root():
    return redirect('/popup')


@app.route('/popup')
def popup():
    # directMappedWords = ASL_Translator.TITLE_TO_URL_MAP.keys()
    return render_template('popup.html')


@app.route('/processinput', methods=['GET', 'POST'])
def processinput():
    # receive input from front-end
    data = request.get_json()

    # parse input
    input_string = data['html_data']
    input_url = data['html_url']

    # grab context from input's webpage
    # check if the URL is HTML before grabbing context
    scraped_data = requests.get(input_url)
    content_type = scraped_data.headers.get('content-type')

    if "text/html" in content_type:
        context = ASL_Translator.scrape(scraped_data)

    # clean up input
    input_words = input_string.strip().split()

    # get lookup result using back-end model
    result = ASL_Translator.access_map(input_words)
    urls = result[0]
    suggestions = result[1]
    original_phrases = result[2]

    # display result for testing purpose
    print(urls)
    print(suggestions)
    # return and send the result to the front-end for usage
    return jsonify({'data': urls, 'suggestions': suggestions, 'original_phrases': original_phrases})
