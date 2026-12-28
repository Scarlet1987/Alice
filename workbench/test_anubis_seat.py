"""Anubis default trial seat (2026-12-27): chat only, Rocinante stays."""
import json, os, subprocess, sys, tempfile
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.join(HERE,"bridge"))
import alice_bridge as bridge
ANUBIS="hf.co/FadedRedStar/Anubis-Mini-8B-v1-heretic-GGUF:Q4_K_M"
ROC="rocinante-x-heresy:latest"
def read(*p): return open(os.path.join(HERE,*p),encoding="utf-8").read()
def test_seat_once_then_picker_sticks():
    assert bridge.MODEL==ANUBIS and bridge.NUM_CTX<=6144
    old=bridge.SAVES_DIR
    with tempfile.TemporaryDirectory() as td:
        bridge.SAVES_DIR=td
        os.makedirs(os.path.join(td,"state"))
        wp=os.path.join(td,"state","world.json")
        json.dump({"version":1,"keys":{"alice_active_model":ROC,"keep":"yes"}},open(wp,"w"))
        assert bridge._active_model([ANUBIS,ROC])==ANUBIS
        keys=json.load(open(wp))["keys"]
        assert keys["alice_active_model"]==ANUBIS and keys["keep"]=="yes"
        assert keys["alice_default_seat_v1"]==ANUBIS
        keys["alice_active_model"]=ROC; json.dump({"version":1,"keys":keys},open(wp,"w"))
        assert bridge._active_model([ANUBIS,ROC])==ROC  # heresy selectable, sticks
        # Missing default never stamps or steals saved choice.
        json.dump({"version":1,"keys":{"alice_active_model":ROC}},open(wp,"w"))
        assert bridge._active_model([ROC])==ROC
        assert "alice_default_seat_v1" not in json.load(open(wp))["keys"]
    bridge.SAVES_DIR=old
def test_picker_and_chat_context():
    tags=read("face-desktop","alice-tags.js")
    assert ANUBIS in tags and "Live-person roleplay voice" in tags
    assert "Rocinante-X · 12B" in tags and "Voice first" in tags
    for face in (read("face-desktop","chat.html"),read("face-mobile","Alice.html")):
        assert "6144" in face and "10240" not in face
    script=r'''global.window=global;require(process.argv[1]);
const a=ALICE_TAGS.modelLine(process.argv[2]); if(!a.includes("Default")||!a.includes("no spill"))throw new Error(a);
const r=ALICE_TAGS.modelLine("rocinante-x-heresy:latest"); if(r.includes("Default")||!r.includes("2.3 GB spill"))throw new Error(r);
if(!ALICE_TAGS.contextLine(4096).includes("6,144"))throw new Error("ctx"); console.log("js ok");'''
    out=subprocess.run(["node","-e",script,os.path.join(HERE,"face-desktop","alice-tags.js"),ANUBIS],capture_output=True,text=True)
    assert out.returncode==0,out.stderr
def test_picker_push_without_seat_stamp_sticks():
    # Regression 2026-12-27: browser pile lacking the seat stamp
    # pushed on Use this model, wiping the stamp; next /api/models
    # re-seated Anubis over the choice. Choice must survive.
    old=bridge.SAVES_DIR
    with tempfile.TemporaryDirectory() as td:
        bridge.SAVES_DIR=td
        os.makedirs(os.path.join(td,"state"))
        wp=os.path.join(td,"state","world.json")
        json.dump({"version":1,"keys":{"alice_active_model":ROC}},open(wp,"w"))
        assert bridge._active_model([ANUBIS,ROC])==ANUBIS
        bridge.write_save({"alice_active_model":ROC,
                           "alice_active_model_at":"9999999999999"},
                          source="desktop")
        keys=json.load(open(wp))["keys"]
        assert keys["alice_default_seat_v1"]==ANUBIS, keys
        assert bridge._active_model([ANUBIS,ROC])==ROC
        # And back to Anubis by picker, same path.
        bridge.write_save({"alice_active_model":ANUBIS,
                           "alice_active_model_at":"9999999999999"},
                          source="mobile")
        assert bridge._active_model([ANUBIS,ROC])==ANUBIS
    bridge.SAVES_DIR=old
def test_use_this_model_both_faces():
    index=read("face-desktop","index.html")
    mobile=read("face-mobile","Alice.html")
    sync=read("face-desktop","alice-save-sync.js")
    for face in (index,mobile):
        assert "Use this model" in face and "Active now" in face
        assert "Preview only" in face
        assert "alice_active_model_at" in face
    assert 'id="use-model"' in mobile and "paintModel" in mobile
    assert "becomeReady" in sync and "readyWaiters" in sync
if __name__=="__main__":
    test_seat_once_then_picker_sticks();test_picker_and_chat_context()
    test_picker_push_without_seat_stamp_sticks();test_use_this_model_both_faces()
    print("anubis seat tests ok")
