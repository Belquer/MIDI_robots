{
    "patcher": {
        "fileversion": 1,
        "appversion": {
            "major": 9,
            "minor": 1,
            "revision": 2,
            "architecture": "x64",
            "modernui": 1
        },
        "classnamespace": "box",
        "rect": [ 304.0, 145.0, 1095.0, 735.0 ],
        "boxes": [
            {
                "box": {
                    "bgcolor": [ 0.125, 0.125, 0.125, 0.0 ],
                    "fgcolor": [ 0.618934978328545, 0.744701397656435, 0.953750108255376, 0.52 ],
                    "id": "obj-23",
                    "maxclass": "rslider",
                    "min": 36.0,
                    "numinlets": 2,
                    "numoutlets": 2,
                    "outlettype": [ "", "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 270.0, 15.0, 618.5, 68.0 ],
                    "size": 88.0
                }
            },
            {
                "box": {
                    "hkeycolor": [ 0.9, 0.65, 0.05, 1.0 ],
                    "id": "obj-22",
                    "maxclass": "kslider",
                    "numinlets": 2,
                    "numoutlets": 2,
                    "outlettype": [ "int", "int" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 270.0, 23.5, 612.0, 53.0 ],
                    "range": 88,
                    "saved_attribute_attributes": {
                        "hkeycolor": {
                            "expression": "themecolor.live_control_selection"
                        }
                    }
                }
            },
            {
                "box": {
                    "id": "obj-21",
                    "maxclass": "toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 575.3333333333333, 175.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-19",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 593.6666666666666, 210.0, 32.0, 22.0 ],
                    "text": "gate"
                }
            },
            {
                "box": {
                    "id": "obj-18",
                    "maxclass": "newobj",
                    "numinlets": 2,
                    "numoutlets": 0,
                    "patching_rect": [ 594.6666666666666, 289.0, 35.0, 22.0 ],
                    "text": "dac~"
                }
            },
            {
                "box": {
                    "id": "obj-17",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "signal" ],
                    "patching_rect": [ 593.6666666666666, 239.0, 39.0, 22.0 ],
                    "text": "click~"
                }
            },
            {
                "box": {
                    "id": "obj-16",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "" ],
                    "patching_rect": [ 40.0, 93.0, 135.0, 22.0 ],
                    "text": "OSC-route /midi_robots"
                }
            },
            {
                "box": {
                    "id": "obj-4",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 373.0, 372.0, 47.0, 22.0 ],
                    "text": "midiout"
                }
            },
            {
                "box": {
                    "id": "obj-3",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 325.0, 310.0, 76.0, 22.0 ],
                    "text": "prepend 144"
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "fontsize": 14.0,
                    "id": "obj-1",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 15.0, 300.0, 22.0 ],
                    "text": "MIDI Robots - ML Music Generation"
                }
            },
            {
                "box": {
                    "id": "obj-2",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 40.0, 300.0, 20.0 ],
                    "text": "Receive OSC from Python on port 7400"
                }
            },
            {
                "box": {
                    "id": "obj-udp",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 40.0, 62.0, 120.0, 22.0 ],
                    "text": "udpreceive 7400"
                }
            },
            {
                "box": {
                    "id": "obj-route1",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 7,
                    "outlettype": [ "", "", "", "", "", "", "" ],
                    "patching_rect": [ 40.0, 120.0, 699.0, 22.0 ],
                    "text": "OSC-route /note /note_on /note_off /transport /energy /beat"
                }
            },
            {
                "box": {
                    "id": "obj-comment-note",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 40.0, 155.0, 120.0, 20.0 ],
                    "text": "note [p v dur]"
                }
            },
            {
                "box": {
                    "id": "obj-unpack-note",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "int", "int", "int" ],
                    "patching_rect": [ 40.0, 175.0, 120.0, 22.0 ],
                    "text": "unpack i i i"
                }
            },
            {
                "box": {
                    "id": "obj-pitch-num",
                    "maxclass": "number",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 40.0, 210.0, 50.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-vel-num",
                    "maxclass": "number",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 100.0, 210.0, 50.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-comment-noteon",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 180.0, 155.0, 100.0, 20.0 ],
                    "text": "note_on [p v]"
                }
            },
            {
                "box": {
                    "id": "obj-unpack-noteon",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "int", "int" ],
                    "patching_rect": [ 180.0, 175.0, 80.0, 22.0 ],
                    "text": "unpack i i"
                }
            },
            {
                "box": {
                    "id": "obj-makenote",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 2,
                    "outlettype": [ "float", "float" ],
                    "patching_rect": [ 180.0, 250.0, 108.0, 22.0 ],
                    "text": "makenote 100 500"
                }
            },
            {
                "box": {
                    "id": "obj-noteout",
                    "maxclass": "newobj",
                    "numinlets": 3,
                    "numoutlets": 0,
                    "patching_rect": [ 180.0, 290.0, 80.0, 22.0 ],
                    "text": "noteout"
                }
            },
            {
                "box": {
                    "id": "obj-comment-transport",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 380.0, 155.0, 80.0, 20.0 ],
                    "text": "transport"
                }
            },
            {
                "box": {
                    "id": "obj-transport-toggle",
                    "maxclass": "toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 380.0, 175.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-comment-energy",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 493.3333333333333, 156.0, 80.0, 20.0 ],
                    "text": "energy"
                }
            },
            {
                "box": {
                    "format": 6,
                    "id": "obj-energy-float",
                    "maxclass": "flonum",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 493.3333333333333, 176.0, 60.0, 22.0 ]
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "id": "obj-comment-controls",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 20.0, 340.0, 300.0, 20.0 ],
                    "text": "--- Controls (send OSC back to Python on 7401) ---"
                }
            },
            {
                "box": {
                    "id": "obj-udpsend",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 40.0, 650.0, 190.0, 22.0 ],
                    "text": "udpsend 127.0.0.1 7401"
                }
            },
            {
                "box": {
                    "id": "obj-comment-temp",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 40.0, 370.0, 80.0, 20.0 ],
                    "text": "temperature"
                }
            },
            {
                "box": {
                    "id": "obj-temp-slider",
                    "maxclass": "slider",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 40.0, 390.0, 120.0, 20.0 ],
                    "size": 200.0
                }
            },
            {
                "box": {
                    "id": "obj-temp-scale",
                    "maxclass": "newobj",
                    "numinlets": 6,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 40.0, 420.0, 160.0, 22.0 ],
                    "text": "scale 0 200 0.1 3."
                }
            },
            {
                "box": {
                    "id": "obj-temp-msg",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 40.0, 450.0, 209.0, 22.0 ],
                    "text": "prepend /midi_robots/ctrl/temperature"
                }
            },
            {
                "box": {
                    "id": "obj-comment-tempo",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 280.0, 370.0, 80.0, 20.0 ],
                    "text": "tempo BPM"
                }
            },
            {
                "box": {
                    "id": "obj-tempo-num",
                    "maxclass": "number",
                    "maximum": 240,
                    "minimum": 0,
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 280.0, 390.0, 60.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-tempo-msg",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 280.0, 420.0, 200.0, 22.0 ],
                    "text": "prepend /midi_robots/ctrl/tempo"
                }
            },
            {
                "box": {
                    "id": "obj-comment-scale",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 40.0, 470.0, 80.0, 20.0 ],
                    "text": "scale"
                }
            },
            {
                "box": {
                    "id": "obj-scale-umenu",
                    "items": [ "major", ",", "minor", ",", "dorian", ",", "mixolydian", ",", "pentatonic_major", ",", "pentatonic_minor", ",", "blues", ",", "chromatic" ],
                    "maxclass": "umenu",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "int", "", "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 40.0, 490.0, 140.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-scale-msg",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 40.0, 520.0, 190.0, 22.0 ],
                    "text": "prepend /midi_robots/ctrl/scale"
                }
            },
            {
                "box": {
                    "id": "obj-comment-key",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 240.0, 470.0, 80.0, 20.0 ],
                    "text": "key"
                }
            },
            {
                "box": {
                    "id": "obj-key-umenu",
                    "items": [ "C", ",", "C#", ",", "D", ",", "D#", ",", "E", ",", "F", ",", "F#", ",", "G", ",", "G#", ",", "A", ",", "A#", ",", "B" ],
                    "maxclass": "umenu",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "int", "", "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 240.0, 490.0, 80.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-key-msg",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 240.0, 520.0, 180.0, 22.0 ],
                    "text": "prepend /midi_robots/ctrl/key"
                }
            },
            {
                "box": {
                    "id": "obj-comment-chrom",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 40.0, 555.0, 90.0, 20.0 ],
                    "text": "chromaticism"
                }
            },
            {
                "box": {
                    "id": "obj-chrom-slider",
                    "maxclass": "slider",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 40.0, 575.0, 120.0, 20.0 ],
                    "size": 100.0
                }
            },
            {
                "box": {
                    "id": "obj-chrom-scale",
                    "maxclass": "newobj",
                    "numinlets": 6,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 40.0, 600.0, 130.0, 22.0 ],
                    "text": "scale 0 100 0. 1."
                }
            },
            {
                "box": {
                    "id": "obj-chrom-msg",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 40.0, 625.0, 220.0, 22.0 ],
                    "text": "prepend /midi_robots/ctrl/chromaticism"
                }
            },
            {
                "box": {
                    "id": "obj-comment-range-low",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 350.0, 555.0, 80.0, 20.0 ],
                    "text": "range low"
                }
            },
            {
                "box": {
                    "id": "obj-range-low-num",
                    "maxclass": "number",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 350.0, 575.0, 50.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-range-low-msg",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 350.0, 605.0, 215.0, 22.0 ],
                    "text": "prepend /midi_robots/ctrl/range_low"
                }
            },
            {
                "box": {
                    "id": "obj-comment-range-high",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 580.0, 555.0, 80.0, 20.0 ],
                    "text": "range high"
                }
            },
            {
                "box": {
                    "id": "obj-range-high-num",
                    "maxclass": "number",
                    "numinlets": 1,
                    "numoutlets": 2,
                    "outlettype": [ "", "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 580.0, 575.0, 50.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-range-high-msg",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 580.0, 605.0, 215.0, 22.0 ],
                    "text": "prepend /midi_robots/ctrl/range_high"
                }
            },
            {
                "box": {
                    "fontface": 1,
                    "id": "obj-comment-kslider",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 405.0, 1.5, 200.0, 20.0 ],
                    "text": "--- MIDI Monitor ---"
                }
            },
            {
                "box": {
                    "id": "obj-comment-beat",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 606.6666666666666, 155.0, 40.0, 20.0 ],
                    "text": "beat"
                }
            },
            {
                "box": {
                    "id": "obj-beat-btn",
                    "maxclass": "button",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "bang" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 606.6666666666666, 175.0, 24.0, 24.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-comment-mode-ctrl",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 500.0, 470.0, 80.0, 20.0 ],
                    "text": "mode"
                }
            },
            {
                "box": {
                    "id": "obj-mode-umenu",
                    "items": [ "autonomous", ",", "jamming", ",", "installation" ],
                    "maxclass": "umenu",
                    "numinlets": 1,
                    "numoutlets": 3,
                    "outlettype": [ "int", "", "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 500.0, 490.0, 120.0, 22.0 ]
                }
            },
            {
                "box": {
                    "id": "obj-mode-msg",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 500.0, 520.0, 195.0, 22.0 ],
                    "text": "prepend /midi_robots/ctrl/mode"
                }
            },
            {
                "box": {
                    "id": "obj-comment-transport-ctrl",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 680.0, 470.0, 80.0, 20.0 ],
                    "text": "transport"
                }
            },
            {
                "box": {
                    "id": "obj-transport-ctrl-toggle",
                    "maxclass": "toggle",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "int" ],
                    "parameter_enable": 1,
                    "patching_rect": [ 680.0, 490.0, 24.0, 24.0 ],
                    "saved_attribute_attributes": {
                        "valueof": {
                            "parameter_enum": [ "off", "on" ],
                            "parameter_initial": [ 1.0 ],
                            "parameter_initial_enable": 1,
                            "parameter_longname": "toggle",
                            "parameter_mmax": 1,
                            "parameter_modmode": 0,
                            "parameter_shortname": "toggle",
                            "parameter_type": 2
                        }
                    },
                    "varname": "toggle"
                }
            },
            {
                "box": {
                    "id": "obj-transport-ctrl-msg",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 680.0, 520.0, 215.0, 22.0 ],
                    "text": "prepend /midi_robots/ctrl/transport"
                }
            },
            {
                "box": {
                    "id": "obj-comment-energy-ctrl",
                    "maxclass": "comment",
                    "numinlets": 1,
                    "numoutlets": 0,
                    "patching_rect": [ 500.0, 555.0, 80.0, 20.0 ],
                    "text": "energy"
                }
            },
            {
                "box": {
                    "id": "obj-energy-slider",
                    "maxclass": "slider",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "parameter_enable": 0,
                    "patching_rect": [ 421.0, 571.0, 120.0, 20.0 ],
                    "size": 100.0
                }
            },
            {
                "box": {
                    "id": "obj-energy-scale",
                    "maxclass": "newobj",
                    "numinlets": 6,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 373.0, 670.0, 130.0, 22.0 ],
                    "text": "scale 0 100 0. 1."
                }
            },
            {
                "box": {
                    "id": "obj-energy-msg",
                    "maxclass": "newobj",
                    "numinlets": 1,
                    "numoutlets": 1,
                    "outlettype": [ "" ],
                    "patching_rect": [ 373.0, 698.0, 200.0, 22.0 ],
                    "text": "prepend /midi_robots/ctrl/energy"
                }
            }
        ],
        "lines": [
            {
                "patchline": {
                    "destination": [ "obj-route1", 0 ],
                    "source": [ "obj-16", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-18", 1 ],
                    "order": 0,
                    "source": [ "obj-17", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-18", 0 ],
                    "order": 1,
                    "source": [ "obj-17", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-17", 0 ],
                    "source": [ "obj-19", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-19", 0 ],
                    "source": [ "obj-21", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-range-high-num", 0 ],
                    "source": [ "obj-23", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-range-low-num", 0 ],
                    "source": [ "obj-23", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-4", 0 ],
                    "source": [ "obj-3", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-19", 1 ],
                    "source": [ "obj-beat-btn", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-udpsend", 0 ],
                    "source": [ "obj-chrom-msg", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-chrom-msg", 0 ],
                    "source": [ "obj-chrom-scale", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-chrom-scale", 0 ],
                    "source": [ "obj-chrom-slider", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-udpsend", 0 ],
                    "source": [ "obj-energy-msg", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-energy-msg", 0 ],
                    "source": [ "obj-energy-scale", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-energy-scale", 0 ],
                    "source": [ "obj-energy-slider", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-udpsend", 0 ],
                    "source": [ "obj-key-msg", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-key-msg", 0 ],
                    "source": [ "obj-key-umenu", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-udpsend", 0 ],
                    "source": [ "obj-mode-msg", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-mode-msg", 0 ],
                    "source": [ "obj-mode-umenu", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-udpsend", 0 ],
                    "source": [ "obj-range-high-msg", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-range-high-msg", 0 ],
                    "source": [ "obj-range-high-num", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-udpsend", 0 ],
                    "source": [ "obj-range-low-msg", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-range-low-msg", 0 ],
                    "source": [ "obj-range-low-num", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-3", 0 ],
                    "order": 0,
                    "source": [ "obj-route1", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-beat-btn", 0 ],
                    "source": [ "obj-route1", 5 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-energy-float", 0 ],
                    "source": [ "obj-route1", 4 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-transport-toggle", 0 ],
                    "source": [ "obj-route1", 3 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-unpack-note", 0 ],
                    "source": [ "obj-route1", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-unpack-noteon", 0 ],
                    "order": 1,
                    "source": [ "obj-route1", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-udpsend", 0 ],
                    "source": [ "obj-scale-msg", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-scale-msg", 0 ],
                    "source": [ "obj-scale-umenu", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-udpsend", 0 ],
                    "source": [ "obj-temp-msg", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-temp-msg", 0 ],
                    "source": [ "obj-temp-scale", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-temp-scale", 0 ],
                    "source": [ "obj-temp-slider", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-udpsend", 0 ],
                    "source": [ "obj-tempo-msg", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-tempo-msg", 0 ],
                    "source": [ "obj-tempo-num", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-udpsend", 0 ],
                    "source": [ "obj-transport-ctrl-msg", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-transport-ctrl-msg", 0 ],
                    "source": [ "obj-transport-ctrl-toggle", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-16", 0 ],
                    "source": [ "obj-udp", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-pitch-num", 0 ],
                    "source": [ "obj-unpack-note", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-vel-num", 0 ],
                    "source": [ "obj-unpack-note", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-22", 1 ],
                    "order": 0,
                    "source": [ "obj-unpack-noteon", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-22", 0 ],
                    "order": 0,
                    "source": [ "obj-unpack-noteon", 0 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-makenote", 1 ],
                    "order": 1,
                    "source": [ "obj-unpack-noteon", 1 ]
                }
            },
            {
                "patchline": {
                    "destination": [ "obj-makenote", 0 ],
                    "order": 1,
                    "source": [ "obj-unpack-noteon", 0 ]
                }
            }
        ],
        "parameters": {
            "obj-transport-ctrl-toggle": [ "toggle", "toggle", 0 ],
            "parameterbanks": {
                "0": {
                    "index": 0,
                    "name": "",
                    "parameters": [ "-", "-", "-", "-", "-", "-", "-", "-" ],
                    "buttons": [ "-", "-", "-", "-", "-", "-", "-", "-" ]
                }
            },
            "inherited_shortname": 1
        },
        "autosave": 0
    }
}