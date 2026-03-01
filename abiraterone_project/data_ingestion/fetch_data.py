import os
import json
import requests
from bs4 import BeautifulSoup
from Bio import Entrez

# Always set your email when using Entrez
Entrez.email = "itsabhishek610@gmail.com"
SEARCH_TERM = "abiraterone"

def fetch_pubmed_abstracts(term, max_results=10):
    print(f"Fetching {max_results} PubMed abstracts for '{term}'...")
    try:
        handle = Entrez.esearch(db="pubmed", term=term, retmax=max_results)
        record = Entrez.read(handle)
        handle.close()
        id_list = record["IdList"]
        print(f"Found {len(id_list)} PubMed IDs.")

        handle = Entrez.efetch(db="pubmed", id=id_list, retmode="xml")
        records = Entrez.read(handle)
        handle.close()

        results = []
        for article in records['PubmedArticle']:
            try:
                title = article['MedlineCitation']['Article']['ArticleTitle']
                abstract = article['MedlineCitation']['Article']['Abstract']['AbstractText'][0]
                url = f"https://pubmed.ncbi.nlm.nih.gov/{article['MedlineCitation']['PMID']}/"
                results.append({
                    "title": title,
                    "content": str(abstract),
                    "url": url,
                    "source": "PubMed",
                    "type": "Abstract"
                })
            except KeyError:
                continue
        return results
    except Exception as e:
        print(f"Error fetching from PubMed: {e}")
        return []

def fetch_medlineplus(term):
    print(f"Fetching MedlinePlus info for '{term}'...")
    # MedlinePlus Connect Web Service (using search)
    url = f"https://wsearch.nlm.nih.gov/ws/query?db=healthTopics&term={term}&retmax=5"
    try:
        response = requests.get(url)
        soup = BeautifulSoup(response.content, 'xml')
        results = []
        for doc in soup.find_all('document'):
            title = doc.find('content', {'name': 'title'}).text if doc.find('content', {'name': 'title'}) else "No Title"
            url = doc.url.text if doc.url else ""
            snippet = doc.find('content', {'name': 'snippet'}).text if doc.find('content', {'name': 'snippet'}) else ""
            
            # remove html tags from snippet
            clean_snippet = BeautifulSoup(snippet, "html.parser").get_text()

            results.append({
                "title": title,
                "content": clean_snippet,
                "url": url,
                "source": "MedlinePlus",
                "type": "Health Topic"
            })
        return results
    except Exception as e:
        print(f"Error fetching from MedlinePlus: {e}")
        return []

def fetch_clinicaltrials(term):
    print(f"Fetching ClinicalTrials for '{term}'...")
    # ClinicalTrials.gov API V2
    url = f"https://clinicaltrials.gov/api/v2/studies?query.term={term}&pageSize=5"
    try:
        response = requests.get(url)
        data = response.json()
        results = []
        for study in data.get("studies", []):
            protocol = study.get("protocolSection", {})
            ident = protocol.get("identificationModule", {})
            desc = protocol.get("descriptionModule", {})
            
            nct_id = ident.get("nctId", "")
            title = ident.get("briefTitle", "")
            brief_summary = desc.get("briefSummary", "")
            
            results.append({
                "title": title,
                "content": brief_summary,
                "url": f"https://clinicaltrials.gov/study/{nct_id}",
                "source": "ClinicalTrials.gov",
                "type": "Trial Summary"
            })
        return results
    except Exception as e:
        print(f"Error fetching ClinicalTrials: {e}")
        return []

def collect_all_data():
    all_data = []
    all_data.extend(fetch_pubmed_abstracts(SEARCH_TERM, max_results=20))
    all_data.extend(fetch_medlineplus(SEARCH_TERM))
    all_data.extend(fetch_clinicaltrials(SEARCH_TERM))
    
    output_file = "raw_abiraterone_data.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(all_data, f, indent=4)
    print(f"Successfully collected {len(all_data)} documents into {output_file}.")

if __name__ == "__main__":
    collect_all_data()
