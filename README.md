# 2026-Final-Project

McKaila Andrews, Fall 2026

Program Goal:

Assign tags and reasoning to each file in the /docs folder. Tags should be "Responsive" or "Not Responsive", "Reason for Responsiveness" based on the specifications provided in specs.docx, "Confidential" of "Not Confidential", "Reason for Confidentiality" based on the specifications provided in specs.docx. To view specs.docx, it will need to be downloaded because it is a word document and cannot be viewed in codespaces. The program will provide all tags in a readable format in summary.txt that can be compared to Case 1 Key.txt in the "Answer Keys" folder for evaluation.


Instructions to Run:

1. Ensure the packages under requirements.txt are installed. See Appendix A.

2. Check that the case folder is structured correctly. It should contain specs.docx and a folder named "docs" which holds all of the case files in .pdf, .docx, and .txt formats. There should be no files named record_audit.txt or summary.txt in the case folder. If there are, delete them or the program will result in an error. See Appendix B for a visual breakdown of the folder structure.

3. Run the program "review_agent.py" in codespaces. It will prompt you for a case name. Type: "Case 1" exactly, it is case-sensitive. Hit "enter" and the program will run.

4. The program creates a record_audit.txt and a summary.txt. The record_audit.txt is just to track and see how the model stored the information it gathered, but it is difficult to read. The summary.txt has broken the review records into a readable format and can be compared against Case 1 Key.txt in the "Answer Keys" folder for accuracy.


How it works:

The program begins by prompting the user for the case folder name. This is case sensitive because the program uses file paths to check that the folder actually exists. Then python checks that the required sub-materials are appropriately structured: a "specs.docx" file and a folder containing case files in .pdf, .docx, or .txt format. It assigns variables to these for reference later on. It also confirms that no record_audit.txt file exists. This is a check to make sure the user is not directing the program to a case that has already been run and completed (in theory this program could be used on multiple cases back-to-back, though the demonstration only has one case folder). If there is a record_audit.txt or summary.txt, the program is cancelled and the user is told to manually delete those files. If these files are not present, the program continues and creates record_audit.txt with columns for each of the five categories that will be recorded: File Name, Responsiveness, Responsiveness Reason, Confidentiality, Confidentiality Reason.

The program lays out strict instructions for the AI model to follow regarding Responsiveness and Confidentiality tagging and it also provides formatting requirements for the record_audit.txt. The program directs the model to only determine Responsiveness and Confidentiality based on the criteria laid out in specs.docx. The program also restricts the model from reading files outside of those in the docs folder and specs.docx. The program then starts a while loop where the model calls a tool each turn, lists all of the files in the docs folder, reads through them and specs.docx, and then writes each of its findings in record_audit.txt. 

record_audit.txt was intended to be the final output in my original design, but I realized it was very difficult to read. I added an additional summary.txt file. It is created after the tool call loops have finished and the model has concluded its work. The program stores the information it gathered during the tool calls in lists that it references to build summary.txt. It sorts the files by file name (ensuring they appear in numerical order) and adds paragraph breaks between each file's coding. The sorting function relies on 3-digit files (010) to avoid placing "10" before "2". Additionally, the model's output sometimes differs from the Answer Key, can vary on program runs, and cannot recognize images in the case files, so I added instructions at the end of summary.txt for a hypothetical employee to ensure a human looks over and finalizes the tagging codes. It has been averaging around 10/11 files correct in my tests.

The tools all include safeguards to ensure that the correct format is maintained, that files are not duplicated, that the correct folders and files are being referenced, that only the listed tools can be called, that only a specified number of turns can run per user input (based on the number of case files present so it does not cut off mid-work). AI assisted me in this design by acting as a "programming tutor": I told it what I was attempting to achieve, asked it to review the code and build a lesson plan around teaching me the new concepts I would need, and then identify errors I made and guide me into fixing them. I came up with some safeguards while it suggested others. AI also showed me how to write the safeguards that rely on concepts we did not learn in class (incorporating .pdf and .docx files, using .split() and .strip() for consistent terminology in record_audit.txt and summary.txt files; os.path.abspath and os.path.basename to cross-check file and folder names and ensure the right ones were being referenced at each stage, sorted(NAME, key=FUNCTION) to sort outputs by file name). 

The mock case materials were all generated by AI using a prompt that required a fictional set of facts based on ice cream. Any similarities to real-life are coincidental.

________________________________________________________________________
Appendix A



Three packages need to be installed to run the program. They are included in the requirements.txt file and can be installed by running this in the Terminal:

	python -m pip install -r requirements.txt

To install them individually:

	1. Requests (to send requests to Ollama):

		In terminal run: 
			python -m pip install requests==2.34.2
		Version is:  
			requests 2.34.2
		*Verifiable here:
			https://pypi.org/project/requests/2.34.2/

	2. pypdf (to read pdfs):

		In the terminal run:
			python -m pip install pypdf==7.2.0
		Version is: 
			pypdf 7.2.0 
		*Verifiable here:
			https://pypi.org/project/pypdf/7.2.0/

	3. python-docx (to read docx):

		In the terminal run: 
			python -m pip install python-docx==1.2.0
		Version is: 
			python-docx 1.2.0
		*Verifiable here:
			https://pypi.org/project/python-docx/1.2.0/

________________________________________________________________________
Appendix B



Here is a visual breakdown (created by AI, view in codespacdes) of the required folder structure that the program checks for:

user-repo/                          	← run the program from here
├── review_agent.py                 	← python code file
├── requirements.txt
├── README.md
├── Answer Keys/                    	← expected results, for checking the model's work
│   ├── Case 1 Key.txt
├── Case 1/          					← case folder: type this name at the prompt
    ├── specs.docx               	  	← required, named exactly this
    ├── docs/                     	 	← required, named exactly this
    │   ├── case file 001
    │   ├── case file 002
    │   └── case file 003
    └── record_audit.txt               	← created BY the program; must NOT exist before a run
    └── summary.txt               		← created BY the program; must NOT exist before a run




