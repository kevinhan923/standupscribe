import sentences


def test_who():

    turns=[{"start":0, "end":4,"n":0},{"start":6,"end": 9,"n":1}]


    assert sentences.who(3,turns)==0
    assert sentences.who(5.5, turns)==1

    assert sentences.who(5,turns) is None




def test_cut():
    assert sentences.cut([0,None,None])==0

    assert sentences.cut([0,0, None,1,1])==3




def test_build():

    text="Any blockers? No, none."

    segments=[{"start":0,"end":5, "text":text}]


    words=[]
    for i,word in enumerate(text.split()):
        words.append({"word": word, "start": i,"end":i+1})


    turns =[{"start":0,"end":2,"n":0}, {"start":2,"end":5,"n":1}]

    rows=sentences.build(segments,words,turns, "mix")



    assert [r["text"] for r in rows]==["Any blockers?", "No, none."]
    assert [r["cluster"] for r in rows] ==[0,1]
