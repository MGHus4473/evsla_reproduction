window.EVSLA_RESULTS = {
  "paper": {
    "title": "Unsupervised Algorithm for Brain Anomalies Localization in Electromagnetic Imaging",
    "doi": "10.1109/TCI.2020.3041922",
    "source_pdf": "/home/xwy/workshop/DAS/EVSLA/Brankovic 等 - 2020 - Unsupervised Algorithm for Brain Anomalies Localization in Electromagnetic Imaging.pdf",
    "paper_frequency_band_ghz": [
      0.5,
      2.0
    ],
    "reproduced_frequency_band_ghz": [
      2.0,
      5.5
    ],
    "paper_frequency_points_simulation": 1001,
    "paper_pixel_size_mm": 3.0,
    "paper_smoothing_pixels": 5,
    "paper_polygon_type": "4-sided statistical fields"
  },
  "config": {
    "frequency_min_hz": 2000000000.0,
    "frequency_max_hz": 5500000000.0,
    "frequency_points": 1001,
    "pixel_size_m": 0.003,
    "smoothing_pixels": 5,
    "candidate_fields": 51,
    "top_fields": 30,
    "display_power": 1.8,
    "random_seed": 20260630,
    "axis_antennas": [
      1,
      9
    ]
  },
  "phantom": {
    "head_axis_radius_m": 0.1,
    "head_half_width_m": 0.08,
    "skin_thickness_m": 0.004,
    "skull_thickness_m": 0.007,
    "csf_thickness_m": 0.003,
    "coupling_relative_permittivity": 45.0,
    "coupling_conductivity_s_m": 0.1,
    "healthy_brain_relative_permittivity": 45.0,
    "blood_relative_permittivity": 60.0,
    "ischemic_relative_permittivity": 34.0
  },
  "antenna_file": "/home/xwy/workshop/DAS/antenna_locations_16.xlsx",
  "antenna_coordinates_m": [
    [
      -0.11538,
      0.0,
      0.0
    ],
    [
      -0.1066,
      -0.05376,
      0.0
    ],
    [
      -0.08159,
      -0.0912,
      0.0
    ],
    [
      -0.04415,
      -0.11621,
      0.0
    ],
    [
      0.0,
      -0.125,
      0.0
    ],
    [
      0.04415,
      -0.11621,
      0.0
    ],
    [
      0.08159,
      -0.0912,
      0.0
    ],
    [
      0.1066,
      -0.05376,
      0.0
    ],
    [
      0.11538,
      0.0,
      0.0
    ],
    [
      0.1066,
      0.05376,
      0.0
    ],
    [
      0.08159,
      0.0912,
      0.0
    ],
    [
      0.04415,
      0.11621,
      0.0
    ],
    [
      0.0,
      0.125,
      0.0
    ],
    [
      -0.04415,
      0.11621,
      0.0
    ],
    [
      -0.08159,
      0.0912,
      0.0
    ],
    [
      -0.1066,
      0.05376,
      0.0
    ]
  ],
  "antenna_coordinates_local_m": [
    [
      -0.11538,
      0.0
    ],
    [
      -0.1066,
      -0.05376
    ],
    [
      -0.08159,
      -0.0912
    ],
    [
      -0.04415,
      -0.11621
    ],
    [
      0.0,
      -0.125
    ],
    [
      0.04415,
      -0.11621
    ],
    [
      0.08159,
      -0.0912
    ],
    [
      0.1066,
      -0.05376
    ],
    [
      0.11538,
      0.0
    ],
    [
      0.1066,
      0.05376
    ],
    [
      0.08159,
      0.0912
    ],
    [
      0.04415,
      0.11621
    ],
    [
      0.0,
      0.125
    ],
    [
      -0.04415,
      0.11621
    ],
    [
      -0.08159,
      0.0912
    ],
    [
      -0.1066,
      0.05376
    ]
  ],
  "symmetry_axis": {
    "axis_antennas": [
      1,
      9
    ],
    "origin_world_m": [
      0.0,
      0.0,
      0.0
    ],
    "axis_unit_world": [
      1.0,
      0.0,
      0.0
    ],
    "normal_unit_world": [
      -0.0,
      1.0,
      0.0
    ],
    "mirror_map_1based": {
      "1": 1,
      "2": 16,
      "3": 15,
      "4": 14,
      "5": 13,
      "6": 12,
      "7": 11,
      "8": 10,
      "9": 9,
      "10": 8,
      "11": 7,
      "12": 6,
      "13": 5,
      "14": 4,
      "15": 3,
      "16": 2
    }
  },
  "field_count_generated": 35,
  "runtime_total_s": 44.39852598198922,
  "scenarios": [
    {
      "key": "hemorrhage_d50",
      "label": "Hemorrhage D=5.0 cm",
      "target_kind": "hemorrhage",
      "diameter_cm": 5.0,
      "local_center_cm": [
        -3.0,
        -3.8
      ],
      "contrast_scale": 1.0,
      "description": "Large spherical hemorrhagic target, paper Fig. 8(a) analogue.",
      "image": "../results/hemorrhage_d50.png",
      "array": "../results/hemorrhage_d50.npz",
      "metrics": {
        "peak_local_m": [
          -0.030999999999999944,
          -0.04399999999999997
        ],
        "estimated_center_local_m": [
          -0.031000238367686377,
          -0.0446440617675289
        ],
        "target_center_local_m": [
          -0.03,
          -0.038
        ],
        "localization_error_cm": 0.6718930983641012,
        "size_factor": 0.16501184499767735,
        "peak_value": 1.0
      },
      "top_fields": [
        {
          "rank": 1,
          "field_id": 34,
          "chosen_side": "negative",
          "dcor_left_right": 0.847342362434755,
          "dcor_to_reference": 0.8474085189507913,
          "residual_negative": 0.48400593809033876,
          "residual_positive": 1.6152946436056173e-06,
          "anomaly_score": 1.0,
          "channels": [
            [
              2,
              6
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              6,
              8
            ]
          ],
          "mirror_channels": [
            [
              12,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              12
            ]
          ]
        },
        {
          "rank": 2,
          "field_id": 28,
          "chosen_side": "negative",
          "dcor_left_right": 0.8526355766059621,
          "dcor_to_reference": 0.8526906989195202,
          "residual_negative": 0.4032731921511621,
          "residual_positive": 1.188453882211984e-06,
          "anomaly_score": 0.9653434192849092,
          "channels": [
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              3,
              7
            ],
            [
              3,
              8
            ]
          ],
          "mirror_channels": [
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              15
            ],
            [
              10,
              15
            ]
          ]
        },
        {
          "rank": 3,
          "field_id": 33,
          "chosen_side": "negative",
          "dcor_left_right": 0.8839019149765196,
          "dcor_to_reference": 0.88394285070439,
          "residual_negative": 0.2982181790448531,
          "residual_positive": 8.379462837696501e-07,
          "anomaly_score": 0.7605312147199267,
          "channels": [
            [
              2,
              5
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              5,
              7
            ],
            [
              5,
              8
            ]
          ],
          "mirror_channels": [
            [
              13,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              13
            ],
            [
              10,
              13
            ]
          ]
        },
        {
          "rank": 4,
          "field_id": 19,
          "chosen_side": "negative",
          "dcor_left_right": 0.8874389888017734,
          "dcor_to_reference": 0.8874930140765844,
          "residual_negative": 0.24937112082697127,
          "residual_positive": 1.5794712810812082e-06,
          "anomaly_score": 0.7373324991516871,
          "channels": [
            [
              2,
              5
            ],
            [
              2,
              6
            ],
            [
              2,
              7
            ],
            [
              5,
              7
            ]
          ],
          "mirror_channels": [
            [
              13,
              16
            ],
            [
              12,
              16
            ],
            [
              11,
              16
            ],
            [
              11,
              13
            ]
          ]
        },
        {
          "rank": 5,
          "field_id": 31,
          "chosen_side": "negative",
          "dcor_left_right": 0.8898276754287389,
          "dcor_to_reference": 0.8898793671399975,
          "residual_negative": 0.29713242740485424,
          "residual_positive": 1.3842045938828047e-06,
          "anomaly_score": 0.7216877066769689,
          "channels": [
            [
              2,
              4
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              4,
              7
            ],
            [
              4,
              8
            ]
          ],
          "mirror_channels": [
            [
              14,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              14
            ],
            [
              10,
              14
            ]
          ]
        },
        {
          "rank": 6,
          "field_id": 27,
          "chosen_side": "negative",
          "dcor_left_right": 0.8959792619849084,
          "dcor_to_reference": 0.8960283575513761,
          "residual_negative": 0.3019590781811562,
          "residual_positive": 1.3697921781678485e-06,
          "anomaly_score": 0.6813909512788872,
          "channels": [
            [
              2,
              6
            ],
            [
              2,
              8
            ],
            [
              3,
              6
            ],
            [
              3,
              8
            ],
            [
              6,
              8
            ]
          ],
          "mirror_channels": [
            [
              12,
              16
            ],
            [
              10,
              16
            ],
            [
              12,
              15
            ],
            [
              10,
              15
            ],
            [
              10,
              12
            ]
          ]
        },
        {
          "rank": 7,
          "field_id": 32,
          "chosen_side": "negative",
          "dcor_left_right": 0.8964612763640235,
          "dcor_to_reference": 0.8965049596007769,
          "residual_negative": 0.280720181340646,
          "residual_positive": 1.297574643122152e-06,
          "anomaly_score": 0.6782436921481069,
          "channels": [
            [
              2,
              5
            ],
            [
              2,
              6
            ],
            [
              2,
              8
            ],
            [
              5,
              8
            ],
            [
              6,
              8
            ]
          ],
          "mirror_channels": [
            [
              13,
              16
            ],
            [
              12,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              13
            ],
            [
              10,
              12
            ]
          ]
        },
        {
          "rank": 8,
          "field_id": 18,
          "chosen_side": "negative",
          "dcor_left_right": 0.8973339295068816,
          "dcor_to_reference": 0.8973781021822564,
          "residual_negative": 0.2518375669067715,
          "residual_positive": 1.7170345752586398e-06,
          "anomaly_score": 0.6725255801985431,
          "channels": [
            [
              2,
              6
            ],
            [
              2,
              7
            ],
            [
              3,
              6
            ],
            [
              3,
              7
            ]
          ],
          "mirror_channels": [
            [
              12,
              16
            ],
            [
              11,
              16
            ],
            [
              12,
              15
            ],
            [
              11,
              15
            ]
          ]
        }
      ],
      "runtime_s": 8.631300037028268
    },
    {
      "key": "hemorrhage_d35",
      "label": "Hemorrhage D=3.5 cm",
      "target_kind": "hemorrhage",
      "diameter_cm": 3.5000000000000004,
      "local_center_cm": [
        2.8000000000000003,
        4.3999999999999995
      ],
      "contrast_scale": 0.88,
      "description": "Medium hemorrhagic target, paper Fig. 8(b) analogue.",
      "image": "../results/hemorrhage_d35.png",
      "array": "../results/hemorrhage_d35.npz",
      "metrics": {
        "peak_local_m": [
          0.02900000000000011,
          0.04900000000000011
        ],
        "estimated_center_local_m": [
          0.027941459744919357,
          0.0480857539049913
        ],
        "target_center_local_m": [
          0.028,
          0.044
        ],
        "localization_error_cm": 0.4086173262799386,
        "size_factor": 0.31805004137874315,
        "peak_value": 1.0
      },
      "top_fields": [
        {
          "rank": 1,
          "field_id": 10,
          "chosen_side": "positive",
          "dcor_left_right": 0.9918266468678308,
          "dcor_to_reference": 0.9918516952342812,
          "residual_negative": 1.9984840926515266e-06,
          "residual_positive": 0.008663247946577768,
          "anomaly_score": 1.0,
          "channels": [
            [
              4,
              6
            ],
            [
              4,
              7
            ],
            [
              4,
              8
            ],
            [
              6,
              8
            ]
          ],
          "mirror_channels": [
            [
              12,
              14
            ],
            [
              11,
              14
            ],
            [
              10,
              14
            ],
            [
              10,
              12
            ]
          ]
        },
        {
          "rank": 2,
          "field_id": 8,
          "chosen_side": "positive",
          "dcor_left_right": 0.9918702963005256,
          "dcor_to_reference": 0.9918953748353939,
          "residual_negative": 1.9890521985079248e-06,
          "residual_positive": 0.00867998128561545,
          "anomaly_score": 0.9946535211825922,
          "channels": [
            [
              4,
              6
            ],
            [
              4,
              8
            ],
            [
              5,
              8
            ],
            [
              6,
              8
            ]
          ],
          "mirror_channels": [
            [
              12,
              14
            ],
            [
              10,
              14
            ],
            [
              10,
              13
            ],
            [
              10,
              12
            ]
          ]
        },
        {
          "rank": 3,
          "field_id": 9,
          "chosen_side": "positive",
          "dcor_left_right": 0.9921573885000697,
          "dcor_to_reference": 0.9921796600993367,
          "residual_negative": 1.5680643799594674e-06,
          "residual_positive": 0.00867933108884539,
          "anomaly_score": 0.9595989319228532,
          "channels": [
            [
              4,
              7
            ],
            [
              4,
              8
            ],
            [
              5,
              7
            ],
            [
              5,
              8
            ]
          ],
          "mirror_channels": [
            [
              11,
              14
            ],
            [
              10,
              14
            ],
            [
              11,
              13
            ],
            [
              10,
              13
            ]
          ]
        },
        {
          "rank": 4,
          "field_id": 28,
          "chosen_side": "positive",
          "dcor_left_right": 0.9937258985948557,
          "dcor_to_reference": 0.9937434148493794,
          "residual_negative": 1.1560593378152442e-06,
          "residual_positive": 0.008109352019712033,
          "anomaly_score": 0.7676916993826285,
          "channels": [
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              3,
              7
            ],
            [
              3,
              8
            ]
          ],
          "mirror_channels": [
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              15
            ],
            [
              10,
              15
            ]
          ]
        },
        {
          "rank": 5,
          "field_id": 34,
          "chosen_side": "positive",
          "dcor_left_right": 0.993886256999263,
          "dcor_to_reference": 0.993908238312712,
          "residual_negative": 1.6456066604913985e-06,
          "residual_positive": 0.007096057110735941,
          "anomaly_score": 0.7478899460581606,
          "channels": [
            [
              2,
              6
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              6,
              8
            ]
          ],
          "mirror_channels": [
            [
              12,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              12
            ]
          ]
        },
        {
          "rank": 6,
          "field_id": 31,
          "chosen_side": "positive",
          "dcor_left_right": 0.9940056030021146,
          "dcor_to_reference": 0.9940236927284033,
          "residual_negative": 1.4438597711370581e-06,
          "residual_positive": 0.01260508663906365,
          "anomaly_score": 0.7334176386601544,
          "channels": [
            [
              2,
              4
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              4,
              7
            ],
            [
              4,
              8
            ]
          ],
          "mirror_channels": [
            [
              14,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              14
            ],
            [
              10,
              14
            ]
          ]
        },
        {
          "rank": 7,
          "field_id": 25,
          "chosen_side": "positive",
          "dcor_left_right": 0.9946508249068793,
          "dcor_to_reference": 0.994671620766701,
          "residual_negative": 1.7086291560212418e-06,
          "residual_positive": 0.012599707486128476,
          "anomaly_score": 0.6543034441834765,
          "channels": [
            [
              2,
              4
            ],
            [
              2,
              8
            ],
            [
              3,
              8
            ],
            [
              4,
              8
            ]
          ],
          "mirror_channels": [
            [
              14,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              15
            ],
            [
              10,
              14
            ]
          ]
        },
        {
          "rank": 8,
          "field_id": 33,
          "chosen_side": "positive",
          "dcor_left_right": 0.9948220475009938,
          "dcor_to_reference": 0.9948344971514196,
          "residual_negative": 8.791238934397662e-07,
          "residual_positive": 0.005689577568715137,
          "anomaly_score": 0.6336419127595839,
          "channels": [
            [
              2,
              5
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              5,
              7
            ],
            [
              5,
              8
            ]
          ],
          "mirror_channels": [
            [
              13,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              13
            ],
            [
              10,
              13
            ]
          ]
        }
      ],
      "runtime_s": 8.769240950001404
    },
    {
      "key": "hemorrhage_d20",
      "label": "Hemorrhage D=2.0 cm",
      "target_kind": "hemorrhage",
      "diameter_cm": 2.0,
      "local_center_cm": [
        -4.6,
        3.5000000000000004
      ],
      "contrast_scale": 0.72,
      "description": "Small hemorrhagic target, paper Fig. 8(c) analogue.",
      "image": "../results/hemorrhage_d20.png",
      "array": "../results/hemorrhage_d20.npz",
      "metrics": {
        "peak_local_m": [
          -0.04899999999999996,
          0.0370000000000001
        ],
        "estimated_center_local_m": [
          -0.04765408441941058,
          0.0367155074620704
        ],
        "target_center_local_m": [
          -0.046,
          0.035
        ],
        "localization_error_cm": 0.2383057095194332,
        "size_factor": 0.830788802939695,
        "peak_value": 1.0
      },
      "top_fields": [
        {
          "rank": 1,
          "field_id": 25,
          "chosen_side": "positive",
          "dcor_left_right": 0.996422022266014,
          "dcor_to_reference": 0.9964450743063951,
          "residual_negative": 1.7666707467122903e-06,
          "residual_positive": 0.0031240452566677684,
          "anomaly_score": 1.0,
          "channels": [
            [
              2,
              4
            ],
            [
              2,
              8
            ],
            [
              3,
              8
            ],
            [
              4,
              8
            ]
          ],
          "mirror_channels": [
            [
              14,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              15
            ],
            [
              10,
              14
            ]
          ]
        },
        {
          "rank": 2,
          "field_id": 34,
          "chosen_side": "positive",
          "dcor_left_right": 0.9964243322032972,
          "dcor_to_reference": 0.9964454461775297,
          "residual_negative": 1.673196174586673e-06,
          "residual_positive": 0.003135828331194795,
          "anomaly_score": 0.9995159654523867,
          "channels": [
            [
              2,
              6
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              6,
              8
            ]
          ],
          "mirror_channels": [
            [
              12,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              12
            ]
          ]
        },
        {
          "rank": 3,
          "field_id": 28,
          "chosen_side": "positive",
          "dcor_left_right": 0.9965345670180012,
          "dcor_to_reference": 0.9965522239358009,
          "residual_negative": 1.1996259239273393e-06,
          "residual_positive": 0.0031349286458682672,
          "anomaly_score": 0.9689374725425615,
          "channels": [
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              3,
              7
            ],
            [
              3,
              8
            ]
          ],
          "mirror_channels": [
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              15
            ],
            [
              10,
              15
            ]
          ]
        },
        {
          "rank": 4,
          "field_id": 33,
          "chosen_side": "positive",
          "dcor_left_right": 0.9970727906150028,
          "dcor_to_reference": 0.9970836717290068,
          "residual_negative": 8.060838282207148e-07,
          "residual_positive": 0.002507741478935556,
          "anomaly_score": 0.8187886267471285,
          "channels": [
            [
              2,
              5
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              5,
              7
            ],
            [
              5,
              8
            ]
          ],
          "mirror_channels": [
            [
              13,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              13
            ],
            [
              10,
              13
            ]
          ]
        },
        {
          "rank": 5,
          "field_id": 26,
          "chosen_side": "positive",
          "dcor_left_right": 0.9970727517663434,
          "dcor_to_reference": 0.9970855600704289,
          "residual_negative": 9.143152215122623e-07,
          "residual_positive": 0.0024987400206063566,
          "anomaly_score": 0.8186376049091852,
          "channels": [
            [
              2,
              5
            ],
            [
              2,
              8
            ],
            [
              3,
              5
            ],
            [
              3,
              8
            ],
            [
              5,
              8
            ]
          ],
          "mirror_channels": [
            [
              13,
              16
            ],
            [
              10,
              16
            ],
            [
              13,
              15
            ],
            [
              10,
              15
            ],
            [
              10,
              13
            ]
          ]
        },
        {
          "rank": 6,
          "field_id": 29,
          "chosen_side": "positive",
          "dcor_left_right": 0.9970770469106733,
          "dcor_to_reference": 0.9970937747520625,
          "residual_negative": 1.4115404267050614e-06,
          "residual_positive": 0.002499231312370289,
          "anomaly_score": 0.8171055661671105,
          "channels": [
            [
              2,
              4
            ],
            [
              2,
              5
            ],
            [
              2,
              8
            ],
            [
              4,
              8
            ],
            [
              5,
              8
            ]
          ],
          "mirror_channels": [
            [
              14,
              16
            ],
            [
              13,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              14
            ],
            [
              10,
              13
            ]
          ]
        },
        {
          "rank": 7,
          "field_id": 32,
          "chosen_side": "positive",
          "dcor_left_right": 0.9970779793518691,
          "dcor_to_reference": 0.9970933833521206,
          "residual_negative": 1.3421231040268063e-06,
          "residual_positive": 0.002499676745616851,
          "anomaly_score": 0.8169556699076143,
          "channels": [
            [
              2,
              5
            ],
            [
              2,
              6
            ],
            [
              2,
              8
            ],
            [
              5,
              8
            ],
            [
              6,
              8
            ]
          ],
          "mirror_channels": [
            [
              13,
              16
            ],
            [
              12,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              13
            ],
            [
              10,
              12
            ]
          ]
        },
        {
          "rank": 8,
          "field_id": 31,
          "chosen_side": "positive",
          "dcor_left_right": 0.9971793921815308,
          "dcor_to_reference": 0.9971964135090661,
          "residual_negative": 1.4748719433238815e-06,
          "residual_positive": 0.0025082778099669596,
          "anomaly_score": 0.7884212943159018,
          "channels": [
            [
              2,
              4
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              4,
              7
            ],
            [
              4,
              8
            ]
          ],
          "mirror_channels": [
            [
              14,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              14
            ],
            [
              10,
              14
            ]
          ]
        }
      ],
      "runtime_s": 9.003494726028293
    },
    {
      "key": "hemorrhage_d10",
      "label": "Hemorrhage D=1.0 cm",
      "target_kind": "hemorrhage",
      "diameter_cm": 1.0,
      "local_center_cm": [
        4.8,
        -5.0
      ],
      "contrast_scale": 0.48,
      "description": "Sub-resolution hemorrhagic target, paper Fig. 8(d) analogue.",
      "image": "../results/hemorrhage_d10.png",
      "array": "../results/hemorrhage_d10.npz",
      "metrics": {
        "peak_local_m": [
          0.04400000000000012,
          -0.05299999999999998
        ],
        "estimated_center_local_m": [
          0.0433615142571916,
          -0.05262292564623072
        ],
        "target_center_local_m": [
          0.048,
          -0.05
        ],
        "localization_error_cm": 0.5328723011368827,
        "size_factor": 2.9793805346802857,
        "peak_value": 1.0
      },
      "top_fields": [
        {
          "rank": 1,
          "field_id": 34,
          "chosen_side": "negative",
          "dcor_left_right": 0.9991413665316454,
          "dcor_to_reference": 0.9991568452504098,
          "residual_negative": 0.0006551438139899768,
          "residual_positive": 1.6217568394106857e-06,
          "anomaly_score": 1.0,
          "channels": [
            [
              2,
              6
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              6,
              8
            ]
          ],
          "mirror_channels": [
            [
              12,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              12
            ]
          ]
        },
        {
          "rank": 2,
          "field_id": 25,
          "chosen_side": "negative",
          "dcor_left_right": 0.9991620188938604,
          "dcor_to_reference": 0.9991771216575358,
          "residual_negative": 0.0007197597168263653,
          "residual_positive": 1.6706021273522252e-06,
          "anomaly_score": 0.975948688824927,
          "channels": [
            [
              2,
              4
            ],
            [
              2,
              8
            ],
            [
              3,
              8
            ],
            [
              4,
              8
            ]
          ],
          "mirror_channels": [
            [
              14,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              15
            ],
            [
              10,
              14
            ]
          ]
        },
        {
          "rank": 3,
          "field_id": 28,
          "chosen_side": "negative",
          "dcor_left_right": 0.9992341008345261,
          "dcor_to_reference": 0.9992471198909626,
          "residual_negative": 0.0007193214556795798,
          "residual_positive": 1.21375887525096e-06,
          "anomaly_score": 0.8922745933236245,
          "channels": [
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              3,
              7
            ],
            [
              3,
              8
            ]
          ],
          "mirror_channels": [
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              15
            ],
            [
              10,
              15
            ]
          ]
        },
        {
          "rank": 4,
          "field_id": 33,
          "chosen_side": "negative",
          "dcor_left_right": 0.9992973882715629,
          "dcor_to_reference": 0.9993047999012722,
          "residual_negative": 0.0005236830499453021,
          "residual_positive": 7.828898552513808e-07,
          "anomaly_score": 0.8201364890803287,
          "channels": [
            [
              2,
              5
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              5,
              7
            ],
            [
              5,
              8
            ]
          ],
          "mirror_channels": [
            [
              13,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              13
            ],
            [
              10,
              13
            ]
          ]
        },
        {
          "rank": 5,
          "field_id": 32,
          "chosen_side": "negative",
          "dcor_left_right": 0.9992976591036922,
          "dcor_to_reference": 0.9993089191308288,
          "residual_negative": 0.0005241214870574247,
          "residual_positive": 1.2999480703796196e-06,
          "anomaly_score": 0.8184674395560092,
          "channels": [
            [
              2,
              5
            ],
            [
              2,
              6
            ],
            [
              2,
              8
            ],
            [
              5,
              8
            ],
            [
              6,
              8
            ]
          ],
          "mirror_channels": [
            [
              13,
              16
            ],
            [
              12,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              13
            ],
            [
              10,
              12
            ]
          ]
        },
        {
          "rank": 6,
          "field_id": 29,
          "chosen_side": "negative",
          "dcor_left_right": 0.9992982550215925,
          "dcor_to_reference": 0.9993090468696858,
          "residual_negative": 0.0005241307897378326,
          "residual_positive": 1.328167187603649e-06,
          "anomaly_score": 0.8179341027887022,
          "channels": [
            [
              2,
              4
            ],
            [
              2,
              5
            ],
            [
              2,
              8
            ],
            [
              4,
              8
            ],
            [
              5,
              8
            ]
          ],
          "mirror_channels": [
            [
              14,
              16
            ],
            [
              13,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              14
            ],
            [
              10,
              13
            ]
          ]
        },
        {
          "rank": 7,
          "field_id": 26,
          "chosen_side": "negative",
          "dcor_left_right": 0.9993112407138058,
          "dcor_to_reference": 0.9993196018570195,
          "residual_negative": 0.0005752980530268527,
          "residual_positive": 8.629235667921873e-07,
          "anomaly_score": 0.8035820812625498,
          "channels": [
            [
              2,
              5
            ],
            [
              2,
              8
            ],
            [
              3,
              5
            ],
            [
              3,
              8
            ],
            [
              5,
              8
            ]
          ],
          "mirror_channels": [
            [
              13,
              16
            ],
            [
              10,
              16
            ],
            [
              13,
              15
            ],
            [
              10,
              15
            ],
            [
              10,
              13
            ]
          ]
        },
        {
          "rank": 8,
          "field_id": 31,
          "chosen_side": "negative",
          "dcor_left_right": 0.9993374058292336,
          "dcor_to_reference": 0.9993483076638966,
          "residual_negative": 0.0005241876540604084,
          "residual_positive": 1.3943335270246854e-06,
          "anomaly_score": 0.7720508835830738,
          "channels": [
            [
              2,
              4
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              4,
              7
            ],
            [
              4,
              8
            ]
          ],
          "mirror_channels": [
            [
              14,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              14
            ],
            [
              10,
              14
            ]
          ]
        }
      ],
      "runtime_s": 8.950261687976308
    },
    {
      "key": "ischemic_d35",
      "label": "Ischemic D=3.5 cm",
      "target_kind": "ischemic",
      "diameter_cm": 3.5000000000000004,
      "local_center_cm": [
        2.0,
        -4.6
      ],
      "contrast_scale": 0.45,
      "description": "Lower-contrast ischemic target, paper Fig. 9 analogue.",
      "image": "../results/ischemic_d35.png",
      "array": "../results/ischemic_d35.npz",
      "metrics": {
        "peak_local_m": [
          0.0200000000000001,
          -0.049999999999999975
        ],
        "estimated_center_local_m": [
          0.018403422003124136,
          -0.050706770719144825
        ],
        "target_center_local_m": [
          0.02,
          -0.046
        ],
        "localization_error_cm": 0.49701863046275496,
        "size_factor": 0.29934121541528774,
        "peak_value": 1.0
      },
      "top_fields": [
        {
          "rank": 1,
          "field_id": 25,
          "chosen_side": "negative",
          "dcor_left_right": 0.9975876513718656,
          "dcor_to_reference": 0.9976056110827398,
          "residual_negative": 0.0028429181164162003,
          "residual_positive": 1.6321703389313716e-06,
          "anomaly_score": 1.0,
          "channels": [
            [
              2,
              4
            ],
            [
              2,
              8
            ],
            [
              3,
              8
            ],
            [
              4,
              8
            ]
          ],
          "mirror_channels": [
            [
              14,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              15
            ],
            [
              10,
              14
            ]
          ]
        },
        {
          "rank": 2,
          "field_id": 28,
          "chosen_side": "negative",
          "dcor_left_right": 0.9977186128973057,
          "dcor_to_reference": 0.9977355128387448,
          "residual_negative": 0.0026294606890109235,
          "residual_positive": 1.2101527526704933e-06,
          "anomaly_score": 0.9457225895701707,
          "channels": [
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              3,
              7
            ],
            [
              3,
              8
            ]
          ],
          "mirror_channels": [
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              15
            ],
            [
              10,
              15
            ]
          ]
        },
        {
          "rank": 3,
          "field_id": 34,
          "chosen_side": "negative",
          "dcor_left_right": 0.9977962839230843,
          "dcor_to_reference": 0.9978142270384812,
          "residual_negative": 0.0019267613016793275,
          "residual_positive": 1.6430575558721372e-06,
          "anomaly_score": 0.913323233201749,
          "channels": [
            [
              2,
              6
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              6,
              8
            ]
          ],
          "mirror_channels": [
            [
              12,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              12
            ]
          ]
        },
        {
          "rank": 4,
          "field_id": 26,
          "chosen_side": "negative",
          "dcor_left_right": 0.9980022428517211,
          "dcor_to_reference": 0.9980119173940981,
          "residual_negative": 0.001972430143899458,
          "residual_positive": 8.106084142550097e-07,
          "anomaly_score": 0.8287857683924555,
          "channels": [
            [
              2,
              5
            ],
            [
              2,
              8
            ],
            [
              3,
              5
            ],
            [
              3,
              8
            ],
            [
              5,
              8
            ]
          ],
          "mirror_channels": [
            [
              13,
              16
            ],
            [
              10,
              16
            ],
            [
              13,
              15
            ],
            [
              10,
              15
            ],
            [
              10,
              13
            ]
          ]
        },
        {
          "rank": 5,
          "field_id": 27,
          "chosen_side": "negative",
          "dcor_left_right": 0.9981494448283628,
          "dcor_to_reference": 0.9981626926411276,
          "residual_negative": 0.0019745642770436066,
          "residual_positive": 1.377709652429875e-06,
          "anomaly_score": 0.76718361724731,
          "channels": [
            [
              2,
              6
            ],
            [
              2,
              8
            ],
            [
              3,
              6
            ],
            [
              3,
              8
            ],
            [
              6,
              8
            ]
          ],
          "mirror_channels": [
            [
              12,
              16
            ],
            [
              10,
              16
            ],
            [
              12,
              15
            ],
            [
              10,
              15
            ],
            [
              10,
              12
            ]
          ]
        },
        {
          "rank": 6,
          "field_id": 33,
          "chosen_side": "negative",
          "dcor_left_right": 0.9981856410764477,
          "dcor_to_reference": 0.9981959545969953,
          "residual_negative": 0.0015393250564501785,
          "residual_positive": 8.4019895319322e-07,
          "anomaly_score": 0.7525111881538239,
          "channels": [
            [
              2,
              5
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              5,
              7
            ],
            [
              5,
              8
            ]
          ],
          "mirror_channels": [
            [
              13,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              13
            ],
            [
              10,
              13
            ]
          ]
        },
        {
          "rank": 7,
          "field_id": 31,
          "chosen_side": "negative",
          "dcor_left_right": 0.9982487107231458,
          "dcor_to_reference": 0.9982619581062988,
          "residual_negative": 0.0018414298736433299,
          "residual_positive": 1.3753733708255178e-06,
          "anomaly_score": 0.7259424930003878,
          "channels": [
            [
              2,
              4
            ],
            [
              2,
              7
            ],
            [
              2,
              8
            ],
            [
              4,
              7
            ],
            [
              4,
              8
            ]
          ],
          "mirror_channels": [
            [
              14,
              16
            ],
            [
              11,
              16
            ],
            [
              10,
              16
            ],
            [
              11,
              14
            ],
            [
              10,
              14
            ]
          ]
        },
        {
          "rank": 8,
          "field_id": 29,
          "chosen_side": "negative",
          "dcor_left_right": 0.9982643299189177,
          "dcor_to_reference": 0.9982774408562919,
          "residual_negative": 0.0017331342738211458,
          "residual_positive": 1.3018336181544143e-06,
          "anomaly_score": 0.7194703217090269,
          "channels": [
            [
              2,
              4
            ],
            [
              2,
              5
            ],
            [
              2,
              8
            ],
            [
              4,
              8
            ],
            [
              5,
              8
            ]
          ],
          "mirror_channels": [
            [
              14,
              16
            ],
            [
              13,
              16
            ],
            [
              10,
              16
            ],
            [
              10,
              14
            ],
            [
              10,
              13
            ]
          ]
        }
      ],
      "runtime_s": 9.044107652967796
    }
  ],
  "notes": [
    "The paper's CST/MIDA 3-D head file is not available in this repository, so this is a reproducible 2-D EVSLA reproduction using a MIDA-like transverse ellipse and the paper's dielectric ranges.",
    "The article's simulation sampled 1001 frequency points; this reproduction keeps 1001 points but uses the requested 2.0-5.5 GHz band.",
    "The symmetry axis is the line connecting antenna 1 and antenna 9.",
    "The display image multiplies EVSLA statistical-field support with frequency-domain residual matched response to avoid broad bright regions from field support alone."
  ]
};
