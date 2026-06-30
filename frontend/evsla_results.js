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
  "field_count_generated": 45,
  "runtime_total_s": 47.69891124498099,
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
          -0.03134213156299665,
          -0.04232799785208031
        ],
        "target_center_local_m": [
          -0.03,
          -0.038
        ],
        "localization_error_cm": 0.45313223831464045,
        "size_factor": 0.16042818263663078,
        "peak_value": 1.0
      },
      "top_fields": [
        {
          "rank": 1,
          "field_id": 27,
          "chosen_side": "negative",
          "dcor_left_right": 0.668722801323211,
          "dcor_to_reference": 0.6648113299685825,
          "residual_negative": 1.2086836253040745,
          "residual_positive": 3.195383188128069e-05,
          "anomaly_score": 1.0,
          "channels": [
            [
              1,
              6
            ],
            [
              1,
              7
            ]
          ],
          "mirror_channels": [
            [
              1,
              12
            ],
            [
              1,
              11
            ]
          ],
          "polygon_local_cm": [
            [
              -11.538,
              0.0
            ],
            [
              4.415,
              -11.620999999999999
            ],
            [
              8.158999999999999,
              -9.120000000000001
            ]
          ]
        },
        {
          "rank": 2,
          "field_id": 11,
          "chosen_side": "negative",
          "dcor_left_right": 0.6723200073663875,
          "dcor_to_reference": 0.6735933421480792,
          "residual_negative": 1.104643689733547,
          "residual_positive": 0.0008791700552279478,
          "anomaly_score": 0.9845010137962634,
          "channels": [
            [
              1,
              7
            ],
            [
              1,
              8
            ]
          ],
          "mirror_channels": [
            [
              1,
              11
            ],
            [
              1,
              10
            ]
          ],
          "polygon_local_cm": [
            [
              -11.538,
              0.0
            ],
            [
              8.158999999999999,
              -9.120000000000001
            ],
            [
              10.66,
              -5.376
            ]
          ]
        },
        {
          "rank": 3,
          "field_id": 30,
          "chosen_side": "negative",
          "dcor_left_right": 0.7621550239244678,
          "dcor_to_reference": 0.7621470121584571,
          "residual_negative": 0.6411387202583735,
          "residual_positive": 5.898414443725774e-07,
          "anomaly_score": 0.7154366721803489,
          "channels": [
            [
              1,
              5
            ],
            [
              1,
              6
            ]
          ],
          "mirror_channels": [
            [
              1,
              13
            ],
            [
              1,
              12
            ]
          ],
          "polygon_local_cm": [
            [
              -11.538,
              0.0
            ],
            [
              0.0,
              -12.5
            ],
            [
              4.415,
              -11.620999999999999
            ]
          ]
        },
        {
          "rank": 4,
          "field_id": 44,
          "chosen_side": "negative",
          "dcor_left_right": 0.847342362434755,
          "dcor_to_reference": 0.8474085189507913,
          "residual_negative": 0.48400593809033876,
          "residual_positive": 1.6152946436056173e-06,
          "anomaly_score": 0.4591291825223885,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              -10.0,
              -0.0
            ]
          ]
        },
        {
          "rank": 5,
          "field_id": 12,
          "chosen_side": "negative",
          "dcor_left_right": 0.8484225825510251,
          "dcor_to_reference": 0.8484733007772657,
          "residual_negative": 0.3860982310877278,
          "residual_positive": 5.397622981106371e-06,
          "anomaly_score": 0.4558938492137738,
          "channels": [
            [
              2,
              9
            ],
            [
              3,
              9
            ]
          ],
          "mirror_channels": [
            [
              9,
              16
            ],
            [
              9,
              15
            ]
          ],
          "polygon_local_cm": [
            [
              11.538,
              0.0
            ],
            [
              -10.66,
              -5.376
            ],
            [
              -8.158999999999999,
              -9.120000000000001
            ]
          ]
        },
        {
          "rank": 6,
          "field_id": 38,
          "chosen_side": "negative",
          "dcor_left_right": 0.8526355766059621,
          "dcor_to_reference": 0.8526906989195202,
          "residual_negative": 0.4032731921511621,
          "residual_positive": 1.188453882211984e-06,
          "anomaly_score": 0.4432173349496477,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              -10.0,
              -0.0
            ]
          ]
        },
        {
          "rank": 7,
          "field_id": 31,
          "chosen_side": "negative",
          "dcor_left_right": 0.8768723884981261,
          "dcor_to_reference": 0.8781447426065675,
          "residual_negative": 0.1992126522277548,
          "residual_positive": 5.32219036969646e-07,
          "anomaly_score": 0.3692154277056921,
          "channels": [
            [
              1,
              4
            ],
            [
              1,
              5
            ]
          ],
          "mirror_channels": [
            [
              1,
              14
            ],
            [
              1,
              13
            ]
          ],
          "polygon_local_cm": [
            [
              -11.538,
              0.0
            ],
            [
              -4.415,
              -11.620999999999999
            ],
            [
              0.0,
              -12.5
            ]
          ]
        },
        {
          "rank": 8,
          "field_id": 43,
          "chosen_side": "negative",
          "dcor_left_right": 0.8839019149765196,
          "dcor_to_reference": 0.88394285070439,
          "residual_negative": 0.2982181790448531,
          "residual_positive": 8.379462837696501e-07,
          "anomaly_score": 0.34918207489711905,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              -10.0,
              -0.0
            ]
          ]
        }
      ],
      "runtime_s": 9.443836705991998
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
          0.04600000000000011
        ],
        "estimated_center_local_m": [
          0.02860619269291023,
          0.04550276524955942
        ],
        "target_center_local_m": [
          0.028,
          0.044
        ],
        "localization_error_cm": 0.1620423702684319,
        "size_factor": 0.29934121541528774,
        "peak_value": 1.0
      },
      "top_fields": [
        {
          "rank": 1,
          "field_id": 28,
          "chosen_side": "positive",
          "dcor_left_right": 0.7795540917614509,
          "dcor_to_reference": 0.7796137329388686,
          "residual_negative": 1.0004432260707892e-06,
          "residual_positive": 0.7042467002718574,
          "anomaly_score": 1.0,
          "channels": [
            [
              3,
              9
            ],
            [
              4,
              9
            ]
          ],
          "mirror_channels": [
            [
              9,
              15
            ],
            [
              9,
              14
            ]
          ],
          "polygon_local_cm": [
            [
              11.538,
              0.0
            ],
            [
              -8.158999999999999,
              9.120000000000001
            ],
            [
              -4.415,
              11.620999999999999
            ]
          ]
        },
        {
          "rank": 2,
          "field_id": 12,
          "chosen_side": "positive",
          "dcor_left_right": 0.8015555318227644,
          "dcor_to_reference": 0.8016077434887877,
          "residual_negative": 1.0785262779080859e-06,
          "residual_positive": 0.6444348638559938,
          "anomaly_score": 0.9001977533593546,
          "channels": [
            [
              2,
              9
            ],
            [
              3,
              9
            ]
          ],
          "mirror_channels": [
            [
              9,
              16
            ],
            [
              9,
              15
            ]
          ],
          "polygon_local_cm": [
            [
              11.538,
              0.0
            ],
            [
              -10.66,
              5.376
            ],
            [
              -8.158999999999999,
              9.120000000000001
            ]
          ]
        },
        {
          "rank": 3,
          "field_id": 27,
          "chosen_side": "positive",
          "dcor_left_right": 0.8662851039487668,
          "dcor_to_reference": 0.8662121056665147,
          "residual_negative": 9.505776661322473e-07,
          "residual_positive": 0.2618306759530024,
          "anomaly_score": 0.606714146560592,
          "channels": [
            [
              1,
              6
            ],
            [
              1,
              7
            ]
          ],
          "mirror_channels": [
            [
              1,
              12
            ],
            [
              1,
              11
            ]
          ],
          "polygon_local_cm": [
            [
              -11.538,
              0.0
            ],
            [
              4.415,
              11.620999999999999
            ],
            [
              8.158999999999999,
              9.120000000000001
            ]
          ]
        },
        {
          "rank": 4,
          "field_id": 11,
          "chosen_side": "positive",
          "dcor_left_right": 0.8755403560681876,
          "dcor_to_reference": 0.875509600635971,
          "residual_negative": 1.0199109089660224e-06,
          "residual_positive": 0.2840365319727971,
          "anomaly_score": 0.564669014787265,
          "channels": [
            [
              1,
              7
            ],
            [
              1,
              8
            ]
          ],
          "mirror_channels": [
            [
              1,
              11
            ],
            [
              1,
              10
            ]
          ],
          "polygon_local_cm": [
            [
              -11.538,
              0.0
            ],
            [
              8.158999999999999,
              9.120000000000001
            ],
            [
              10.66,
              5.376
            ]
          ]
        },
        {
          "rank": 5,
          "field_id": 29,
          "chosen_side": "positive",
          "dcor_left_right": 0.9172016425932907,
          "dcor_to_reference": 0.9172237113863324,
          "residual_negative": 5.515043409032399e-07,
          "residual_positive": 0.12764212350697177,
          "anomaly_score": 0.375595345429542,
          "channels": [
            [
              4,
              9
            ],
            [
              5,
              9
            ]
          ],
          "mirror_channels": [
            [
              9,
              14
            ],
            [
              9,
              13
            ]
          ],
          "polygon_local_cm": [
            [
              11.538,
              0.0
            ],
            [
              -4.415,
              11.620999999999999
            ],
            [
              0.0,
              12.5
            ]
          ]
        },
        {
          "rank": 6,
          "field_id": 10,
          "chosen_side": "positive",
          "dcor_left_right": 0.9918266468678308,
          "dcor_to_reference": 0.9918516952342812,
          "residual_negative": 1.9984840926515266e-06,
          "residual_positive": 0.008663247946577768,
          "anomaly_score": 0.03704537551380165,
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
          ],
          "polygon_local_cm": [
            [
              -4.415,
              -0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              -4.415,
              7.178089996649526
            ]
          ]
        },
        {
          "rank": 7,
          "field_id": 8,
          "chosen_side": "positive",
          "dcor_left_right": 0.9918702963005256,
          "dcor_to_reference": 0.9918953748353939,
          "residual_negative": 1.9890521985079248e-06,
          "residual_positive": 0.00867998128561545,
          "anomaly_score": 0.036847313198334196,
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
          ],
          "polygon_local_cm": [
            [
              -4.415,
              -0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              -4.415,
              7.178089996649526
            ]
          ]
        },
        {
          "rank": 8,
          "field_id": 9,
          "chosen_side": "positive",
          "dcor_left_right": 0.9921573885000697,
          "dcor_to_reference": 0.9921796600993367,
          "residual_negative": 1.5680643799594674e-06,
          "residual_positive": 0.00867933108884539,
          "anomaly_score": 0.03554870277572508,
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
          ],
          "polygon_local_cm": [
            [
              -4.415,
              -0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              -4.415,
              7.178089996649526
            ]
          ]
        }
      ],
      "runtime_s": 9.51223624998238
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
          -0.04599999999999996,
          0.0370000000000001
        ],
        "estimated_center_local_m": [
          -0.04730459587698378,
          0.036058651813041756
        ],
        "target_center_local_m": [
          -0.046,
          0.035
        ],
        "localization_error_cm": 0.16800934686795482,
        "size_factor": 0.802140913183154,
        "peak_value": 1.0
      },
      "top_fields": [
        {
          "rank": 1,
          "field_id": 27,
          "chosen_side": "positive",
          "dcor_left_right": 0.8870471200184858,
          "dcor_to_reference": 0.887337299136728,
          "residual_negative": 8.904294708060323e-07,
          "residual_positive": 0.22113488889236282,
          "anomaly_score": 1.0,
          "channels": [
            [
              1,
              6
            ],
            [
              1,
              7
            ]
          ],
          "mirror_channels": [
            [
              1,
              12
            ],
            [
              1,
              11
            ]
          ],
          "polygon_local_cm": [
            [
              -11.538,
              0.0
            ],
            [
              4.415,
              11.620999999999999
            ],
            [
              8.158999999999999,
              9.120000000000001
            ]
          ]
        },
        {
          "rank": 2,
          "field_id": 11,
          "chosen_side": "positive",
          "dcor_left_right": 0.8979120746710549,
          "dcor_to_reference": 0.8983253613758964,
          "residual_negative": 9.273992695709191e-07,
          "residual_positive": 0.2241253786422277,
          "anomaly_score": 0.9034084337912581,
          "channels": [
            [
              1,
              7
            ],
            [
              1,
              8
            ]
          ],
          "mirror_channels": [
            [
              1,
              11
            ],
            [
              1,
              10
            ]
          ],
          "polygon_local_cm": [
            [
              -11.538,
              0.0
            ],
            [
              8.158999999999999,
              9.120000000000001
            ],
            [
              10.66,
              5.376
            ]
          ]
        },
        {
          "rank": 3,
          "field_id": 12,
          "chosen_side": "positive",
          "dcor_left_right": 0.9825104004137009,
          "dcor_to_reference": 0.9825428715762927,
          "residual_negative": 1.0457108353132281e-06,
          "residual_positive": 0.024125921447842882,
          "anomaly_score": 0.1548729036849154,
          "channels": [
            [
              2,
              9
            ],
            [
              3,
              9
            ]
          ],
          "mirror_channels": [
            [
              9,
              16
            ],
            [
              9,
              15
            ]
          ],
          "polygon_local_cm": [
            [
              11.538,
              0.0
            ],
            [
              -10.66,
              5.376
            ],
            [
              -8.158999999999999,
              9.120000000000001
            ]
          ]
        },
        {
          "rank": 4,
          "field_id": 35,
          "chosen_side": "positive",
          "dcor_left_right": 0.996422022266014,
          "dcor_to_reference": 0.9964450743063951,
          "residual_negative": 1.7666707467122903e-06,
          "residual_positive": 0.0031240452566677684,
          "anomaly_score": 0.03163988818091837,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              -0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              -10.0,
              0.0
            ]
          ]
        },
        {
          "rank": 5,
          "field_id": 44,
          "chosen_side": "positive",
          "dcor_left_right": 0.9964243322032972,
          "dcor_to_reference": 0.9964454461775297,
          "residual_negative": 1.673196174586673e-06,
          "residual_positive": 0.003135828331194795,
          "anomaly_score": 0.031624573381956185,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              -0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              -10.0,
              0.0
            ]
          ]
        },
        {
          "rank": 6,
          "field_id": 38,
          "chosen_side": "positive",
          "dcor_left_right": 0.9965345670180012,
          "dcor_to_reference": 0.9965522239358009,
          "residual_negative": 1.1996259239273393e-06,
          "residual_positive": 0.0031349286458682672,
          "anomaly_score": 0.03065707328554831,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              -0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              -10.0,
              0.0
            ]
          ]
        },
        {
          "rank": 7,
          "field_id": 43,
          "chosen_side": "positive",
          "dcor_left_right": 0.9970727906150028,
          "dcor_to_reference": 0.9970836717290068,
          "residual_negative": 8.060838282207148e-07,
          "residual_positive": 0.002507741478935556,
          "anomaly_score": 0.025906380594086856,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              -0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              -10.0,
              0.0
            ]
          ]
        },
        {
          "rank": 8,
          "field_id": 36,
          "chosen_side": "positive",
          "dcor_left_right": 0.9970727517663434,
          "dcor_to_reference": 0.9970855600704289,
          "residual_negative": 9.143152215122623e-07,
          "residual_positive": 0.0024987400206063566,
          "anomaly_score": 0.025901602280021453,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              -0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              -10.0,
              0.0
            ]
          ]
        }
      ],
      "runtime_s": 9.623652056965511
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
          0.04471035807707343,
          -0.05151750487654267
        ],
        "target_center_local_m": [
          0.048,
          -0.05
        ],
        "localization_error_cm": 0.3622784154680873,
        "size_factor": 3.093972093706451,
        "peak_value": 1.0
      },
      "top_fields": [
        {
          "rank": 1,
          "field_id": 29,
          "chosen_side": "negative",
          "dcor_left_right": 0.9970520460509723,
          "dcor_to_reference": 0.9970604676826438,
          "residual_negative": 0.0037119561339008468,
          "residual_positive": 5.085150766926921e-07,
          "anomaly_score": 1.0,
          "channels": [
            [
              4,
              9
            ],
            [
              5,
              9
            ]
          ],
          "mirror_channels": [
            [
              9,
              14
            ],
            [
              9,
              13
            ]
          ],
          "polygon_local_cm": [
            [
              11.538,
              0.0
            ],
            [
              -4.415,
              -11.620999999999999
            ],
            [
              0.0,
              -12.5
            ]
          ]
        },
        {
          "rank": 2,
          "field_id": 28,
          "chosen_side": "negative",
          "dcor_left_right": 0.998796896142136,
          "dcor_to_reference": 0.9988131661677948,
          "residual_negative": 0.0037328310685373705,
          "residual_positive": 9.271796160119062e-07,
          "anomaly_score": 0.40680779500816877,
          "channels": [
            [
              3,
              9
            ],
            [
              4,
              9
            ]
          ],
          "mirror_channels": [
            [
              9,
              15
            ],
            [
              9,
              14
            ]
          ],
          "polygon_local_cm": [
            [
              11.538,
              0.0
            ],
            [
              -8.158999999999999,
              -9.120000000000001
            ],
            [
              -4.415,
              -11.620999999999999
            ]
          ]
        },
        {
          "rank": 3,
          "field_id": 31,
          "chosen_side": "negative",
          "dcor_left_right": 0.9987759798876522,
          "dcor_to_reference": 0.9999931945909322,
          "residual_negative": 5.521816032274684e-07,
          "residual_positive": 5.406460036968481e-07,
          "anomaly_score": 0.2915894936017007,
          "channels": [
            [
              1,
              4
            ],
            [
              1,
              5
            ]
          ],
          "mirror_channels": [
            [
              1,
              14
            ],
            [
              1,
              13
            ]
          ],
          "polygon_local_cm": [
            [
              -11.538,
              0.0
            ],
            [
              -4.415,
              -11.620999999999999
            ],
            [
              0.0,
              -12.5
            ]
          ]
        },
        {
          "rank": 4,
          "field_id": 44,
          "chosen_side": "negative",
          "dcor_left_right": 0.9991413665316454,
          "dcor_to_reference": 0.9991568452504098,
          "residual_negative": 0.0006551438139899768,
          "residual_positive": 1.6217568394106857e-06,
          "anomaly_score": 0.2899374927612762,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              -10.0,
              -0.0
            ]
          ]
        },
        {
          "rank": 5,
          "field_id": 35,
          "chosen_side": "negative",
          "dcor_left_right": 0.9991620188938604,
          "dcor_to_reference": 0.9991771216575358,
          "residual_negative": 0.0007197597168263653,
          "residual_positive": 1.6706021273522252e-06,
          "anomaly_score": 0.28296411590155435,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              -10.0,
              -0.0
            ]
          ]
        },
        {
          "rank": 6,
          "field_id": 38,
          "chosen_side": "negative",
          "dcor_left_right": 0.9992341008345261,
          "dcor_to_reference": 0.9992471198909626,
          "residual_negative": 0.0007193214556795798,
          "residual_positive": 1.21375887525096e-06,
          "anomaly_score": 0.25870385844283905,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              -10.0,
              -0.0
            ]
          ]
        },
        {
          "rank": 7,
          "field_id": 43,
          "chosen_side": "negative",
          "dcor_left_right": 0.9992973882715629,
          "dcor_to_reference": 0.9993047999012722,
          "residual_negative": 0.0005236830499453021,
          "residual_positive": 7.828898552513808e-07,
          "anomaly_score": 0.2377883173659863,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              -10.0,
              -0.0
            ]
          ]
        },
        {
          "rank": 8,
          "field_id": 42,
          "chosen_side": "negative",
          "dcor_left_right": 0.9992976591036922,
          "dcor_to_reference": 0.9993089191308288,
          "residual_negative": 0.0005241214870574247,
          "residual_positive": 1.2999480703796196e-06,
          "anomaly_score": 0.23730439733161074,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              -10.0,
              -0.0
            ]
          ]
        }
      ],
      "runtime_s": 9.549901905993465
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
          0.0170000000000001,
          -0.05299999999999998
        ],
        "estimated_center_local_m": [
          0.01658282130178659,
          -0.051916089295088695
        ],
        "target_center_local_m": [
          0.02,
          -0.046
        ],
        "localization_error_cm": 0.6832073097017227,
        "size_factor": 0.252569150506649,
        "peak_value": 1.0
      },
      "top_fields": [
        {
          "rank": 1,
          "field_id": 12,
          "chosen_side": "negative",
          "dcor_left_right": 0.9903273194595442,
          "dcor_to_reference": 0.9903423251144443,
          "residual_negative": 0.038907072243669,
          "residual_positive": 1.0471937447789964e-06,
          "anomaly_score": 1.0,
          "channels": [
            [
              2,
              9
            ],
            [
              3,
              9
            ]
          ],
          "mirror_channels": [
            [
              9,
              16
            ],
            [
              9,
              15
            ]
          ],
          "polygon_local_cm": [
            [
              11.538,
              0.0
            ],
            [
              -10.66,
              -5.376
            ],
            [
              -8.158999999999999,
              -9.120000000000001
            ]
          ]
        },
        {
          "rank": 2,
          "field_id": 42,
          "chosen_side": "negative",
          "dcor_left_right": 0.993593515463175,
          "dcor_to_reference": 0.9936012266452497,
          "residual_negative": 0.014534196827508842,
          "residual_positive": 1.309361696149165e-06,
          "anomaly_score": 0.6623968469704518,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              -10.0,
              -0.0
            ]
          ]
        },
        {
          "rank": 3,
          "field_id": 39,
          "chosen_side": "negative",
          "dcor_left_right": 0.9936201254719856,
          "dcor_to_reference": 0.9936272859878246,
          "residual_negative": 0.014541978623820107,
          "residual_positive": 1.3018335947467303e-06,
          "anomaly_score": 0.6596616049598679,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              -10.0,
              -0.0
            ]
          ]
        },
        {
          "rank": 4,
          "field_id": 11,
          "chosen_side": "negative",
          "dcor_left_right": 0.9945454861017764,
          "dcor_to_reference": 0.9923728907945687,
          "residual_negative": 0.025934000623754245,
          "residual_positive": 1.0265419514816503e-06,
          "anomaly_score": 0.6315866295940967,
          "channels": [
            [
              1,
              7
            ],
            [
              1,
              8
            ]
          ],
          "mirror_channels": [
            [
              1,
              11
            ],
            [
              1,
              10
            ]
          ],
          "polygon_local_cm": [
            [
              -11.538,
              0.0
            ],
            [
              8.158999999999999,
              -9.120000000000001
            ],
            [
              10.66,
              -5.376
            ]
          ]
        },
        {
          "rank": 5,
          "field_id": 40,
          "chosen_side": "negative",
          "dcor_left_right": 0.9946228123944677,
          "dcor_to_reference": 0.9946308674530662,
          "residual_negative": 0.012119740622961908,
          "residual_positive": 2.2806045100927335e-06,
          "anomaly_score": 0.5559238378483472,
          "channels": [
            [
              2,
              4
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
              4,
              6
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
              14,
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
              12,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              -10.0,
              -0.0
            ]
          ]
        },
        {
          "rank": 6,
          "field_id": 27,
          "chosen_side": "negative",
          "dcor_left_right": 0.9961269650170035,
          "dcor_to_reference": 0.9968271379657051,
          "residual_negative": 0.024772960210771574,
          "residual_positive": 9.615220388671838e-07,
          "anomaly_score": 0.378870018593486,
          "channels": [
            [
              1,
              6
            ],
            [
              1,
              7
            ]
          ],
          "mirror_channels": [
            [
              1,
              12
            ],
            [
              1,
              11
            ]
          ],
          "polygon_local_cm": [
            [
              -11.538,
              0.0
            ],
            [
              4.415,
              -11.620999999999999
            ],
            [
              8.158999999999999,
              -9.120000000000001
            ]
          ]
        },
        {
          "rank": 7,
          "field_id": 28,
          "chosen_side": "negative",
          "dcor_left_right": 0.9963736501619719,
          "dcor_to_reference": 0.9963877320343993,
          "residual_negative": 0.03747748040050565,
          "residual_positive": 9.824656752858175e-07,
          "anomaly_score": 0.37464400842699375,
          "channels": [
            [
              3,
              9
            ],
            [
              4,
              9
            ]
          ],
          "mirror_channels": [
            [
              9,
              15
            ],
            [
              9,
              14
            ]
          ],
          "polygon_local_cm": [
            [
              11.538,
              0.0
            ],
            [
              -8.158999999999999,
              -9.120000000000001
            ],
            [
              -4.415,
              -11.620999999999999
            ]
          ]
        },
        {
          "rank": 8,
          "field_id": 38,
          "chosen_side": "negative",
          "dcor_left_right": 0.997123899067531,
          "dcor_to_reference": 0.9971371182245868,
          "residual_negative": 0.01917977413399097,
          "residual_positive": 1.2101527234098786e-06,
          "anomaly_score": 0.2970709615222865,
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
          ],
          "polygon_local_cm": [
            [
              -10.0,
              0.0
            ],
            [
              10.0,
              0.0
            ],
            [
              10.0,
              -0.0
            ],
            [
              -10.0,
              -0.0
            ]
          ]
        }
      ],
      "runtime_s": 9.56916756904684
    }
  ],
  "notes": [
    "The paper's CST/MIDA 3-D head file is not available in this repository, so this is a reproducible 2-D EVSLA reproduction using a MIDA-like transverse ellipse and the paper's dielectric ranges.",
    "The article's simulation sampled 1001 frequency points; this reproduction keeps 1001 points but uses the requested 2.0-5.5 GHz band.",
    "The symmetry axis is the line connecting antenna 1 and antenna 9.",
    "Antenna 1 and antenna 9 are included through axis-anchored triangular mirror fields, such as 1-8-7 versus 1-10-11.",
    "The display image multiplies EVSLA statistical-field support with frequency-domain residual matched response to avoid broad bright regions from field support alone."
  ]
};
