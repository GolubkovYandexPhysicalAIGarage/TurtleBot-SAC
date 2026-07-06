import argparse
from pathlib import Path

from stable_baselines3 import SAC
from stable_baselines3.common.callbacks import CheckpointCallback
from stable_baselines3.common.monitor import Monitor

from my_robot_env.robot_env import TurtleBotNavEnv


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument('--timesteps', type=int, default=50_000)
    p.add_argument('--logdir', type=str, default='/workspace/ros2_ws/runs/sac_turtlebot')
    p.add_argument('--model-out', type=str, default='/workspace/ros2_ws/models/sac_turtlebot')
    return p.parse_args()


def main():
    args = parse_args()
    tb_dir = Path(args.logdir)
    out_path = Path(args.model_out)
    tb_dir.mkdir(parents=True, exist_ok=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    env = Monitor(TurtleBotNavEnv())

    ckpt = CheckpointCallback(
        save_freq=5000,
        save_path=str(out_path.parent / 'checkpoints'),
        name_prefix='sac_turtlebot',
    )

    model = SAC(
        'MlpPolicy',
        env,
        verbose=1,
        tensorboard_log=str(tb_dir),
        learning_rate=3e-4,
        buffer_size=50_000,
        batch_size=256,
        gamma=0.99,
    )

    try:
        model.learn(total_timesteps=args.timesteps, callback=ckpt)
        model.save(str(out_path))
        print(out_path)
    finally:
        env.close()


if __name__ == '__main__':
    main()
