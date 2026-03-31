import os
import requests
import base64
import json
import argparse

sess = requests.Session()
parser = argparse.ArgumentParser(
                    prog='AnalyticsSource Import/Export',
                    description='Imports/creates/Exports Analytics source configuration from AppD',
                    epilog='Mode must be chosen')

parser.add_argument('-l', '--list_file', help='When exporting, specify a list of source names to export', default="")
parser.add_argument('-i', '--import_file', help='When importing, a json to import', default="")
parser.add_argument('-m', '--mode', help='Mode must be i=Import,e=Export,c=create', required=True)
parser.add_argument('-c', '--creation_json', help='when creating a simple source, the json used to specify the reduced stats', default="")
parser.add_argument('-d', '--controller_domain', help='controller domain to import to or export from', required=True)
parser.add_argument('-s', '--secure', help='specify for https', action='store_true')
parser.add_argument('-p', '--port', help='specify port', default="8090")

args = parser.parse_args()

proto = "http"
if args.secure:
    proto = "https"
controller=f"{proto}://{args.controller_domain}:{args.port}/controller"

def main():
    login_to_controller()
    if args.mode == "c":
        usage = False
        if args.creation_json == "":
            usage = True
        try:
            with open(args.creation_json, 'r') as f:
                creation_json = json.load(f)
            for creation_instance in creation_json:
                if creation_instance["name"] == "" or creation_instance["sourcetype"] == "" or creation_instance["sourcefile"] == "" or len(creation_instance["excludelist"]) < 0:
                    usage = True
        except Exception as e:
            print(e)
            usage = True
    
        if usage:
            print("creation json must be included (-c file.json)")
            print("it must be of the format:")
            print('[{"name":"new_source_name1", "sourcetype":"new_source_type1","sourcefile":"/opt/appd/logfile1.txt", "excludelist":["*.log"]},')
            print(' {"name":"new_source_name2", "sourcetype":"new_source_type2","sourcefile":"/opt/appd/logfile2.txt", "excludelist":["*.log"]}]')
            exit(1)
         
        for creation_instance in creation_json:
            try:
                create_source(creation_instance["name"], creation_instance["sourcefile"], creation_instance["sourcetype"], creation_instance["excludelist"])
            except Exception as e:
                print(f"problem creating source {creation_instance['name']}")
                print(e)
                exit(1)
    
    elif args.mode == "e":
        sources_filter = []
        if args.list_file != "":
            sources_filter = get_sources_filter()
        sources_json = get_source_json(sources_filter)
        with open(f'./sources_export_{args.controller_domain}.json', 'w') as f:
            json.dump(sources_json, f, indent=2)
    
    elif args.mode == "i":
        if args.import_file == "":
            print("specify a json file to import using the -i flag")
            exit(1)
        with open(args.import_file, 'r') as f:
            sources_json = json.load(f)
        create_source_from_json(sources_json)
    
    else:
        print("mode must be c, e or i")

def login_to_controller():

    postdata = {
        "userName":os.environ["APPD_USER"],
        "password":(base64.b64encode((os.environ["APPD_PASS"]).encode("ascii"))).decode("ascii"),
        "accountName":"customer1"
    }
    #print(postdata)

    headers = {
        "Accept": "application/json,  text/plain, */*",
        "Content-Type": "application/x-www-form-urlencoded"
    }

    response = sess.post(f"{controller}/auth?action=login", data=postdata, headers=headers)
    print(response)

def create_source(name, path_and_file, sourcetype, blacklist_glob_array):
    source_json = {
      "collectionType":"FILE",
      "fileCollectionConfiguration":
      {
        "path":path_and_file,
        "blacklistGlobs":blacklist_glob_array
      },
      "networkCollectionConfiguration":None,
      "multiLineType":"NONE",
      "fieldConfigurations":[],
      "collectNumThreads":5,
      "collectWaitTime":30,
      "collectLastNHours":None,
      "name":name,
      "sourceType":"SourceType",
      "enabled":True
    }

    headers = {
        "Accept": "application/json,  text/plain, */*",
        "Content-Type": "application/json;charset=UTF-8"
    }

    resp = sess.post(f"{controller}/restui/analytics/logsources", headers=headers, data=json.dumps(source_json))
    print(resp.content)
    print(resp.status_code)
    print(resp)

def get_sources_filter():
    sff = []
    with open(args.listfile) as f:
        sff = f.read().splitlines()
    print(sff)
    return sff

def get_source_json(sff=[]):
    no_filter = False
    if not sff:
        no_filter = True
    headers = {
        "Accept": "application/json,  text/plain, */*",
        "Content-Type": "application/json;charset=UTF-8"
    }
    resp = sess.get(f"{controller}/restui/analytics/logsources", headers=headers)
    sources_export = resp.json()
    sources_export_filtered = []
    keys_to_delete = [
        "id", 
        "version",
        "createdBy",
        "createdOn",
        "modifiedBy",
        "modifiedOn",
        "importedFromSourceId",
        "disableImportedSourceId",
        "nameUnique",
        "builtIn"
    ]
    file_configuration_keys_to_delete = [
        "id",
        "version",
        "name",
        "nameUnique",
    ]
    for source in sources_export:
        if source["name"] in sff or no_filter:
            for key in keys_to_delete:
                del source[key]
            for key in file_configuration_keys_to_delete:
                del source["fileCollectionConfiguration"][key]
            sources_export_filtered.append(source)
    return sources_export_filtered

def create_source_from_json(source_array):
    headers = {
        "Accept": "application/json,  text/plain, */*",
        "Content-Type": "application/json;charset=UTF-8"
    }

    for source_json in source_array:
        #source_json["name"] = source_json["name"] + "_test"

        resp = sess.post(f"{controller}/restui/analytics/logsources", headers=headers, data=json.dumps(source_json))
        print(resp.content)
        print(resp.status_code)
        print(resp)

if __name__ == '__main__':
    main()
