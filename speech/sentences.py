def who(time,turns):

    n=None
    gap=1


    for t in turns:
        if t["start"]<=time<=t["end"]:
            return t["n"]

        far=min(abs(time-t["start"]), abs(time-t["end"]))


        if far<gap:
            gap=far
            n=t["n"]

    return n




def top(labels):
    found=[n for n in labels if n is not None]

    return max(found,key=found.count, default=None)



def cut(labels):

    main=top(labels)

    rest=[n for n in labels if n!=main]
    second =top(rest)


    if second is None or rest.count(second)<=0.3*len(labels):
        return 0


    return max(labels.index(main),labels.index(second))





def row(track,start,end, text,labels):

    n=top(labels)

    return {"track": track,"start":start,"end": end,"text":text.strip(),"cluster":n,"flag": n is None,}




def build(segments, words,turns,track):

    starts=[s["start"] for s in segments]+[float("inf")]

    out=[]



    for i,s in enumerate(segments):

        group=[w for w in words if starts[i]<=w["start"]<starts[i+1]]

        if not group:
            group=[s]


        labels=[who((w["start"]+w["end"])/2, turns) for w in group]

        k=cut(labels)


        if k==0:
            out.append(row(track,s["start"],s["end"],s["text"],labels))
            continue

        glue=" "

        if " " not in s["text"]:
            glue =""


        for a,b in [(0, k),(k,len(group))]:
            part=group[a:b]

            text=glue.join(w["word"] for w in part)
            out.append(row(track,part[0]["start"], part[-1]["end"],text,labels[a:b]))


    return out
