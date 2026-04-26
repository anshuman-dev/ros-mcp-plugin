from setuptools import setup

package_name = 'so101_agent_bridge'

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
    maintainer='Anshuman Singh',
    maintainer_email='mailsinghanshuman@gmail.com',
    description='ROS 2 bridge between the SO-101 MCP server and so101_ros2_bridge hardware driver',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'bridge_node = so101_agent_bridge.bridge_node:main',
        ],
    },
)
