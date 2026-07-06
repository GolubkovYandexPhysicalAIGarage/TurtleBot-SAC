from setuptools import setup

package_name = 'my_robot_env'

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
    description='my_robot_env',
    license='MIT',
    entry_points={
        'console_scripts': [
            'manual_drive = my_robot_env.manual_drive:main',
        ],
    },
)
