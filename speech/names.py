import numpy as np


def score(a,b):
    return float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)))




def prints(db,members):

    out={}


    for member in members:

        query={"member": member, "status": "ready"}

        rows=[p["vector"] for p in db.voiceprints.find(query)]


        if rows:
            mean=np.mean(rows, axis=0)
            out[member]=(mean/np.linalg.norm(mean)).tolist()

    return out





def match(clusters,vectors,prints, extra):

    named=[]


    for c in clusters:
        if c["n"] not in vectors or not prints:
            continue


        scores={}
        for member in prints:
            scores[member]=score(vectors[c["n"]],prints[member])

        order=sorted(scores,key=scores.get, reverse=True)



        c["speaker"]=order[0]
        c["score"]=scores[order[0]]

        c["flag"]=c["score"]<0.40


        if len(order)>1:
            c["second"]=scores[order[1]]

            if c["score"]-c["second"]<0.15:
                c["flag"] =True

        named.append(c)



    named.sort(key=lambda c: c["score"])


    for c in named[:extra]:
        c["speaker"]=None
        c["flag"]=True


    for c in named:
        c["score"]=round(c["score"], 2)

        if c["second"] is not None:
            c["second"]=round(c["second"],2)


    return clusters




def settled(clusters):

    for c in clusters:
        if c["speaker"] is None or c["flag"]:

            return False
        
    return True
