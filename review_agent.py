import os
import sys
import glob
import requests
from pypdf import PdfReader
from docx import Document
import pprint

API_URL = "https://ollama.com/api/chat"
HEADERS = {"Authorization": "Bearer " + os.environ["OLLAMA_API_KEY"]}
#Provide tool schemas which describe the existance of each tool to the model and tell it when it would be used
read_file_tool_schema = {
    "type": "function",
    "function": {
        "name": "read_file",
        "description": "Use this to read the specs doc for responsiveness specifications and the case files that will require tagging. Each file can only be read once.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "the path of the file to read"},
            },
            "required": ["path"]
        }    
    }
}

list_files_schema = {
    "type": "function",
    "function": {
        "name": "list_files",
        "description": "Use this to list the names of the case files in the docs subfolder of whichever folder the user requested.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "the path of the directory from which to list the files, which must be the docs folder inside the user's requested folder."}
            },
            "required": ["path"]

        }
    }
}

write_file_schema = {
    "type": "function",
    "function": {
        "name": "write_file",
        "description": "Use this to append one review record per case file only to the record_audit document, which can only include responses for each of these 5 categories (File Name | Responsiveness | Responsiveness Reason | Confidentiality | Confidentiality Reason), separated by '|'.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "the path to write the record_audit document."},
                "content": {"type": "string", "description": "one record line in the required format appended to the record_audit doc."}
            },
            "required": ["path", "content"]
        }
    }
}

#Informs read_file tool how to read specified file types.
def read_document(file_path):
    lowercase_path = file_path.lower()
    
    if lowercase_path.endswith(".txt"):
        with open(file_path, "r") as file:
            file_content = file.read()
        return file_content
    
    elif lowercase_path.endswith(".pdf"):
        reader = PdfReader(file_path)
        page_text = []
        for page in reader.pages:
            page_text.append(page.extract_text())
        text = "\n".join(page_text)
        stripped_text = text.strip()
        if stripped_text == "":
            return f"{file_path} has undetectable text and requires human review."     
        else:
            return text
      
    elif lowercase_path.endswith(".docx"):
        doc = Document(file_path)
        paragraph_text = []
        for paragraph in doc.paragraphs:
            paragraph_text.append(paragraph.text)
        text = "\n".join(paragraph_text)
        stripped_text = text.strip()
        if stripped_text == "":
            return f"{file_path} has undetectable text and requires human review."     
        else:
            return text

    else:
        return f"Unknown file type for {file_path} so it could not be read."

#Ensure summary document sorts the files in alphabetical order regardless of cases.
def by_file_name(record):
    return record[0].upper()


def agent(messages):
    #Start by telling the agent what tools it will be using.
    tools = [
        read_file_tool_schema, list_files_schema, write_file_schema, 
    ]

    #Define the model and how it will communicate with the user.
    payload = {
        "model": "gpt-oss:20b",
        "messages": messages,
        "stream": False,
        "tools": tools
    }

    #Establish the response format and timeout so it doesn't buffer endlessly.
    response = requests.post(
        API_URL,
        headers=HEADERS,
        json=payload,
        timeout=300,
    ) #This sends info to Ollama's server for it to then send back a response.

    response.raise_for_status()
    data = response.json() #This converts Ollama's response into Python dictionary.
    message = data ["message"] #This specifically creates a reference to the message FROM Ollama.
    return message

#Ask the user for input.
folder_name = input(f"What is the case's folder name? Please ensure the folder contains a 'specs.docx' file and "
                    f"a folder named 'docs' which contains the case files before starting. The case files should be numbered with three digits each, "
                    f"such as '001' and '010' or they may not be sorted correctly in the summary document. ")
if not os.path.isdir(folder_name):
    sys.exit(f"Error: the folder '{folder_name}' was not found. Please try again.")
print("Folder name " + folder_name + " found. Continuing.")

#Ensure the case folder the user requests already has a specs document.
specs_docx_path = f"{folder_name}/specs.docx"
normalized_specs_path = os.path.abspath(specs_docx_path)
if not os.path.isfile(specs_docx_path):
    sys.exit(f"Error: The named case folder does not include a specs.docx file. This is needed to check Responsiveness. "
             f"If there is a specs file please make sure it is named this exactly: 'specs.docx'.")
print("File name " + specs_docx_path + " found. Continuing.")

#Ensure the case folder the user requests already has a docs folder.
docs_path = f"{folder_name}/docs"
if not os.path.isdir(docs_path):
    sys.exit(f"Error: The named case folder does not include a docs folder. This is needed to store the case files. "
             f"If there is a folder containing the case files please make sure it is named this exactly: 'docs'.")
print("Folder name " + docs_path + " found. Correct case folder structure confirmed. Continuing.")

#Ensure the docs folder has case files to review and an allowed list to reference during tool calls.
files_to_list = os.listdir(docs_path) 
confirmed_files = []
allowed_list = [normalized_specs_path]
for file in files_to_list:
    name = os.path.abspath(f"{docs_path}/{file}")
    if not os.path.isfile(name):
        continue
    confirmed_files.append(file)
    allowed_list.append(name)
if len(confirmed_files) == 0:
    sys.exit(f"Error: There are no case files in the docs folder. Please add the case files and restart.")
else:
    file_count = len(confirmed_files)

#Ensure the case folder the user requests does not have a record_audit file and then create one per the appropriate structure.
record_audit_file_path = f"{folder_name}/record_audit.txt"
if os.path.isfile(record_audit_file_path):
    sys.exit(f"Error: The record_audit document for the named case folder already exists. If it is inaccurate, it must be deleted manually before proceeding.")
with open(record_audit_file_path, "w") as f:
    f.write("Tag record for " + folder_name + ":\nFile Name | Responsiveness | Responsiveness Reason | Confidentiality | Confidentiality Reason\n")
print("Record_audit file " + record_audit_file_path + " created. Continuing.")

#Ensure the case folder the user requests does not have a summary file and then create one per the appropriate structure.
summary_path = f"{folder_name}/summary.txt"
if os.path.isfile(summary_path):
    sys.exit(f"Error: The summary document for the named case folder already exists. If it is inaccurate, it must be deleted manually before proceeding.")
 
#Instructions that tell the Model what to do once the user provides a case folder name.
tool_called = True
messages = [
   {"role": "user",
    "content": f"The user has provided {folder_name} which contains {specs_docx_path} and {docs_path}. " 
        f"Step 1: Start by reading {specs_docx_path} to determine what makes a file Responsive or Not Responsive. "
        f"Step 2: List the files in {docs_path} and read each file exactly once. Supported file types are: .txt, .docx, and .pdf. "
        f"Step 3: After reading each file, write one record line to the record_audit document {record_audit_file_path}. "
        f"Step 4: Ensure each record is written in the exact format of these 5 categories: " 
        f"'File Name | Responsiveness | Responsiveness Reason | Confidentiality | Confidentiality Reason', separated by '|'. "
        f"Step 5: File Name should be recorded as the file name only, not the full file path. " 
        f"Step 6: Responsiveness should be recorded as 'Responsive' or 'Not Responsive' based on the contents of {specs_docx_path}. "
        f"If the contents of the file are relevant to the described investigation in {specs_docx_path} then mark it as 'Responsive'. "
        f"Step 7: There should be no '|' inside the Responsiveness Reason. Use this field to explain your Responsiveness choice. "
        f"Step 8: Confidentiality should be recorded as 'Confidential' if the case file contents include mention of: "
        f"'confidential', any personal or financial information, any trade secrets or legally confidential internal business information, "
        f"instructions by a party to keep internal, or any attorney-client privilege. Use your judgment based on the subject matter and "
        f"how it is relevant to those involved. "
        f"Step 9: Confidentiality should be recorded as 'Not Confidential' if the case file contents include no mention of: "
        f"'confidential', any personal or financial information, any trade secrets or legally confidential internal business information, "
        f"instructions by a party to keep internal, or any attorney-client privilege. Use your judgment based on the subject matter and "
        f"how it is relevant to those involved. "
        f"Step 10: There should be no '|' inside the contents of the Confidentiality Reason. Use this field to explain "
        f"why the document was or was not confidential. "
        f"Step 11: Once every case file in {docs_path} is recorded, alert the user that you are finished and provide the "
        f"{summary_path} for their review and the {record_audit_file_path} file location for audit. "
        f"Remind them that the best practice is for human review following model output. "
        f"Make no further tool calls. "
        }
] 
#Calculate max rounds for timeout using: 2 rounds per document, 1 retry per document, 5 rounds for the spec and the listing and the completion message.
MAX_COUNT = (file_count * 3) + 5
current_count = 0

filepaths_already_read = []
filenames_already_read = []
files_recorded_in_record_auditdoc = []
validated_records = []

while tool_called:
    message = agent(messages) #previous message is overwritten with current message FROM Ollama
    messages.append(message) #current Ollama message (model) is filed in the messages cabinet (added to transcript)
    print(message) #prints current message for user's viewing
    tool_called = "tool_calls" in message

    #If a tool is called the program must loop through each tool called. Creates a for loop for each tool_call in the tool_calls.
    if tool_called:
        print("tool called!")
        tool_calls = message["tool_calls"]
        #tool_call = tool_calls[0]

        for tool_call in tool_calls:

            function_name = tool_call["function"]["name"]
            function_arguments = tool_call["function"]["arguments"]

            #Tell python what to do when the model calls each tool.
            if function_name == "list_files":
                path = function_arguments["path"]
                #Check that the model is requesting list contents from the /docs folder in the folder the user requested.
                model_identified_doc_folder = os.path.abspath(path)
                correct_doc_folder = os.path.abspath(docs_path)                
                if model_identified_doc_folder != correct_doc_folder:
                    print(f"Error. Model appears to have confused folders and is attempting to list the files in {model_identified_doc_folder}, which may or may not exist.")
                    output = f"Incorrect folder for list-building is targeted. List content should be gathered from {correct_doc_folder}. Do not request to list from {model_identified_doc_folder} again."
                else:    
                    print(f"arguments for list_files: {path}")                   
                    files = glob.glob(f"{path}/*")
                    output = files
 
                    
            elif function_name == "read_file":
                path = function_arguments["path"]
                #with open(path, "r") as file:
                #   file_content = file.read()
                #output = file_content
                #Adding a guard in case the model calls a file to read that it has already read or is not on the file list.
                normalized_path = os.path.abspath(path)
                file_name = os.path.basename(path)
                if normalized_path in filepaths_already_read:
                    print(f"Skip duplicate call for {normalized_path}, it was already read.")
                    output = f"{path} was already read; do not request to read it again."
                elif normalized_path not in allowed_list:
                    print(f"{normalized_path} is not on the allowed reading list.")
                    output = f"{normalized_path} does not match a name on the list of case files. Please only read names that match {allowed_list}."
                
                else:
                    print(f"Reading {normalized_path}")
                    output = read_document(path)
                    filepaths_already_read.append(normalized_path)
                    filenames_already_read.append(file_name)
                    
                
            elif function_name == "write_file":
                path = function_arguments["path"]
                content = function_arguments["content"]
                #Confirm that the model is writing in the correct record_audit file. If not, error.
                model_identified_record_audit_path = os.path.abspath(path)
                correct_record_audit_file_path = os.path.abspath(record_audit_file_path)
                if model_identified_record_audit_path != correct_record_audit_file_path:
                    print(f"Error. Model appears to have confused documents and is attempting to write content in {model_identified_record_audit_path}.")
                    output = f"Incorrect file for writing is targeted. Content should be written in {correct_record_audit_file_path}. Do not request to write in {model_identified_record_audit_path} again."
                else:
                    single_line = content.strip().split("\n")
                    columns_check = content.strip().split("|")
                    file_name_to_record = os.path.basename(columns_check[0].strip())
                    if len(columns_check) != 5:
                        output = f"Change is rejected because it is not split into 5 columns separated by '|'."
                    #Ensure responses for Responsiveness and Confidentiality columns are "Responsive/Confidential" or "Not Responsive/Not Confidential" only.
                    elif columns_check[1].strip() not in ["Responsive", "Not Responsive"]:
                        output = f"Change is rejected because response for Responsiveness column is not 'Responsive' or 'Not Responsive'."
                    elif columns_check[3].strip() not in ["Confidential", "Not Confidential"]:
                        output = f"Change is rejected because response for Confidentiality column is not 'Confidential' or 'Not Confidential'."
                    elif columns_check[2].strip() == "":
                        output = f"Change is rejected because nothing is listed under Responsiveness Reason."
                    elif columns_check[4].strip() == "":
                        output = f"Change is rejected because nothing is listed under Confidentiality Reason."
                    #Ensure only one line is written to the file.
                    elif len(single_line) != 1:
                        output = f"Content needs to be in a single line. It is currently: {single_line}"
                    #Ensure the specs document is not being recorded as a case file.
                    elif file_name_to_record == os.path.basename(specs_docx_path):
                        output = f"The case file you are trying to record cannot be the specs document. Please record from the file you have read, not the specs document."
                    #Ensure the case file has actually been read by the model by checking the filenames_already_read list.
                    elif file_name_to_record not in filenames_already_read:
                        output = f"The name of the case file you are trying to record does not appear to have been read. Please read the case file before recording it."
                    #Ensure the case file has not been recorded previously and is now a duplicate by checking the files_recorded_in_record_auditdoc list.
                    elif file_name_to_record in files_recorded_in_record_auditdoc:
                        output = f"The name of the case file you are trying to record is already recorded. Please read and record new case files only."
                    else:
                        stripped_fields = columns_check[0].strip(), columns_check[1].strip(), columns_check[2].strip(), columns_check[3].strip(), columns_check[4].strip()
                        validated_records.append(stripped_fields)
                        with open(path, "a") as file:
                            file.write(content.strip() + "\n")
                        files_recorded_in_record_auditdoc.append(file_name_to_record)
                        output = f"Review record written to {path} with content: {content}"

            else:
                output = f"The requested tool {function_name} does not exist."
        
            tool_message = {
                "role": "tool",
                "content": f"The output of tool {function_name} is: {output}"
            }
            messages.append(tool_message) #code files the tool result
    

    current_count = current_count + 1
    if current_count == MAX_COUNT:
        print("Turn limit reached, closing loop")
        break

#Check that each case file has been accounted for.
missed_case_files = []
case_files_list = os.listdir(docs_path)

for file in case_files_list:

    #Skip over anything that is not a file.
    if not os.path.isfile(f"{docs_path}/{file}"):
        continue

    #Add missing files to the missed_case_files list.
    if file not in files_recorded_in_record_auditdoc:
        missed_case_files.append(file)

missed_cases = "\n".join(sorted(missed_case_files, key=str.upper))

#Add a closing to the summary that notes what files, if any, were missed.

with open(summary_path, "w") as f:
 
    f.write("FINAL REPORT:\n\n")
        
    for record in sorted(validated_records, key=by_file_name):
        f.write(f"Document: {record[0]}\n")
        f.write(f"Responsiveness: {record[1]}\n")
        f.write(f"Responsiveness Reason: {record[2]}\n")
        f.write(f"Confidentiality: {record[3]}\n")
        f.write(f"Confidentiality Reason: {record[4]}\n\n")
        
    if len(missed_case_files) != 0:
        results = (f"The following documents were missed during review and subsequently not recorded:\n {missed_cases}. Please review model output for accuracy and "
        f"check all files for images, which the model cannot detect and did not factor into the record.\n")
        f.write(results)
        print(results)
    else:   
        results = (f"All documents are reviewed and recorded. Please review model output for accuracy and check all files for images, "
        f"as the model cannot detect them and has not accounted them in the record.\n")
        f.write(results)
        print(results)

    print("summary " + summary_path + " created. Work complete.")
    
#last_message = messages[-1]
#printer(last_message)
pprint.pprint(messages)
#printer(messages)
        

