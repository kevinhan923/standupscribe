import gridfs


def save(db):
    files=gridfs.GridFSBucket(db, bucket_name="audio")

    key=files.upload_from_stream("play.m4a", b"0123456789")

    db.meetings.update_one({},{"$set":{"audio.play":key}})





def test_play(client,db,meeting):

    save(db)

    out=client.get(f"/meetings/{meeting['_id']}/audio")

    assert out.status_code==200
    assert out.mimetype=="audio/mp4"


    assert out.data==b"0123456789"




def test_range(client,db,meeting):

    save(db)

    path=f"/meetings/{meeting['_id']}/audio"

    out=client.get(path,headers={"Range":"bytes=2-5"})

    assert out.status_code==206
    assert out.data==b"2345"




def test_record(client,db,meeting):

    path =f"/meetings/{meeting['_id']}/record"

    assert client.get(path).status_code ==400

    db.meetings.update_one({},{"$set":{"status":"new","mode":"room"}})
    out =client.get(path)

    assert out.status_code==200

    assert 'data-mode="room"' in out.text
