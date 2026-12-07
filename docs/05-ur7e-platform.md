# 05. UR7e platform facts and implications

All facts were verified on official pages on 29 November 2026. Implications are marked [I].

| Item | Official source says | Implication |
| --- | --- | --- |
| Payload, reach, repeatability | 7.5 kg; 920 mm; ±0.03 mm ([datasheet](https://www.universal-robots.com/manuals/latest/en/datasheets/ur7e/)) | Not the bottleneck [I] |
| Built-in F/T | Range ±50 N / ±10 Nm; precision ±3.5 N / ±0.2 Nm; accuracy ±4.0 N / ±0.3 Nm (same datasheet) | The same order as the 2–4 N probe forces. Characterize it, or add an external sensor [I] |
| Safety functions | 23 configurable (datasheet) | The last line of defense. Configure force, speed and planes [I] |
| RTDE | Up to 500 Hz on e-Series; port 30004; may skip packets under load; one client per input variable ([RTDE guide](https://docs.universal-robots.com/tutorials/communication-protocol-tutorials/rtde-guide.html)) | 500 Hz ceiling. The PC side is not hard real-time [I] |
| RTDE fields | `ft_raw_wrench` (flange frame, since 5.9.0); `actual_TCP_force` (payload-compensated); input `external_force_torque` | An external sensor can be injected [I] |
| `force_mode` | Task frame, compliance selection, wrench, type, limits; dynamic changes via URScript threads ([UR article](https://universal-robots.com/articles/ur-articles/urscript-dynamic-force-control)) | A black-box baseline [I] |
| `direct_torque` | Joint torques at 500 Hz; gravity and friction compensation; must be called every step; bypasses compliance features; Direct Torque Control V1 released in PolyScope 5.23 / 10.10 ([script manual 5.26](https://www.universal-robots.com/manuals/EN/HTML/SW5_26/Content/prod-scriptmanual/all_scripts/direct_torque.htm)) | True impedance is possible but risky. Check your software version [I] |
| ROS 2 driver | `ForceModeController`, `PassthroughTrajectoryController`, `FreedriveModeController`, `ToolContactController`; position, velocity and effort control listed ([overview](https://docs.universal-robots.com/Universal_Robots_ROS_Documentation/rolling/doc/ur_robot_driver/ur_robot_driver/doc/overview.html)) | Fine for supervisory layers [I] |
| Model files | `ur_description` changelog 2025-10-01: "Update ur7e physical parameters to match ur5e" ([index.ros.org](https://index.ros.org/p/ur_description/)); MuJoCo Menagerie has UR5e and UR10e only ([Menagerie](https://www.Github.com/google-deepmind/mujoco_menagerie)) | Start from the UR5e MJCF and verify against official parameters [?] |

## Measured on your rig (from the sonata-groot report)

- Pose published at about 480 Hz.
- B-mode at 18.4 Hz.
- Median contact force 3.2–3.8 N.
- Policy inference median 93.9 ms, maximum 812 ms.

---

<p align="center"><a href="../README.md">← Back to overview</a></p>
