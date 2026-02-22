# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Create a Github repository called breacher in my github 
Breacher Tool.
Author: Iam Phasm 

Always remember:

for every finished task after testing and confirming that it works you need  to do the following: 

- before editing previous versions take a copy of the file and put in a folder called older-versions and the filename should be breacher-<version>.py for each time
- Commit and push to Github
- Update CHANGES.md with new version and the changes made to the tool
- 

General:
--------------------------------------------
I want to make a python script that uses predifined API`S to lookup breached data. In first version i just want to hardcode using this api: breachdirectory.p.rapidapi.com, but define the api key in the breacher-api.config (see below). 


The API`s used should be defined in a breacher-api.config file in same folder as the tool. 
In this file the user needs to put in their api credentials like in the example below:

breachdirectory=<input api key here>



This api (breachdirectory.p.rapidapi.com) has these functions: 


auto: Returns passwords, SHA-1 hashes, and sources given any username or email.
sources: Returns sources given username or email.
password: Returns how many times a given password has been leaked.
domain: Returns passwords, SHA-1 hashes, and sources given any domain (Limited to 1000 results for security).
dehash: Attempts to decrypt a given hash.

and usage within a pythonscript can look like this: 

example---
import requests

url = "https://breachdirectory.p.rapidapi.com/"

## querystring defines the functions (those above) and "term" defines the user and in this example that is kristiandaaejohansen@gmail.com.
querystring = {"func":"auto","term":"kristiandaaejohansen@gmail.com"}

headers = {
	"x-rapidapi-key": "f7a4a2b9aamsh6fd172a4a196dccp1ea35bjsn0829c28d2e41",
	"x-rapidapi-host": "breachdirectory.p.rapidapi.com"
}

response = requests.get(url, headers=headers, params=querystring)

print(response.json())
example finished:----

The usage should be like this:

breacher -f <func> -u <email> -w <file to write results to>

--

C
