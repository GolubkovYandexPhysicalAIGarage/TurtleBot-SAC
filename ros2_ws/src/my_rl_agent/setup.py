from setuptools import setup

package_name = 'my_rl_agent'

setup(
    name=package_name,
    version='0.1.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='you',
    maintainer_email='you@example.com',
    description='my_rl_agent',
    license='MIT',
    entry_points={
        'console_scripts': [
            'train_agent = my_rl_agent.train_agent:main',
            'eval_agent = my_rl_agent.eval_agent:main',
        ],
    },
)
