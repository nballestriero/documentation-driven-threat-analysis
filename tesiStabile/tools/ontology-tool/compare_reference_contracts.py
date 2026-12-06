"""CLI adapter; all comparison logic is in ddta_ontology.reference_comparison."""
import argparse
import json
from rdflib import Graph, URIRef
from ddta_ontology.reference_comparison import compare


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',required=True,nargs='+',help='Project Turtle files')
    p.add_argument('--knowledge',required=True,nargs='+',help='Generated ontology Turtle files')
    p.add_argument('--function',required=True,help='Full function IRI')
    p.add_argument('--reference',help='Optional full reference contract IRI')
    p.add_argument('--mode',choices=['explore','explicit'],default='explore')
    p.add_argument('--limit',type=int,default=10000)
    a=p.parse_args()
    project,knowledge=Graph(),Graph()
    for path in a.project: project.parse(path,format='turtle')
    for path in a.knowledge: knowledge.parse(path,format='turtle')
    print(json.dumps(compare(project,knowledge,URIRef(a.function),mode=a.mode,reference=a.reference,limit=a.limit),ensure_ascii=True,indent=2))

if __name__=='__main__': main()
