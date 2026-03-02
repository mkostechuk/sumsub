This project is a simple CLI python script.

### Main objective:
Provide an easy to use CLI tool to summarize IPv4 network lists for routing. The less rules you have in the routing table - the easier it is to maintain.
But this tool should be particularly careful not to include in the output extra networks that are not in the original input list.

### Main function:
1. Accept a file as an input. The lines in the file are CIDR subnets or individual IP addresses. One per line
2. Perform summarization of adjacent or overlapping networks
3. Output a sorted summarized list as a file. One per line. By default the name of the output file should be auto-generated from the input filename, adding "_out" before the file extension, but user should be able to define a filename if they choose to do so
4. Output short summary of the job done to the console

### Secondary function:
1. With "-s" key given the script should sort the networks/IPs in the provided file in place

### Error handling:
1. If an input file is empty or contains no valid network entries, then exit with an error code and output a human readable message into stdout
2. The lines that cannot be parsed as IP/CIDR should be skipped with a warning to stdout

### Project instructions:
1. Initialise the project with git and uv
2. Create a .gitignore file with common temporary/unwanted files and folders
3. The project should have a reasonable test coverage. Tests must be run after every change
4. Do not make assumptions - ask questions to clarify any doubts
5. After I approve the plan, write it into todo.md file, stick to it, and update as you work through it
6. Once done, write a README.md file briefly describing the project and how to use the script

### Test cases:

##### First test:
Input list:
- 10.0.10.0/24
- 10.0.11.0/24

Result:
- 10.0.10.0/23

Reason: 
- Adjacent subnets can be summarized into one /23 subnet 

##### Second test:
Input list:
- 172.16.0.0/16
- 172.16.100.100

Result:
- 172.16.0.0/16

Reason:
- 172.16.100.100 is included in 172.16.0.0/16 thus no need to list it separately


##### Third test:
Input list:
- 192.168.3.0/24
- 192.168.4.0/24
- 192.168.4.2/32
- 192.168.1.0/24
- 192.168.5.0/24

Result:
- 192.168.1.0/24
- 192.168.3.0/24
- 192.168.4.0/23

Reason: 
- 192.168.1.0/24 is not adjacent so we keep it as is
- 192.168.4.2/32 is included in 192.168.4.0/24 thus no need to list it separately
- 192.168.4.0/24 and 192.168.5.0/24 gets summarized into 192.168.4.0/23
- Despite 192.168.3.0/24 being adjacent to 192.168.4.0/23 we cannot summarize it without including extra networks that are not on the input list, so it stays as is

##### Fourth test:
Input list:
- 34.0.0.0/10
- 34.64.0.0/10
- 34.128.0.0/10
- 35.192.0.0/14
- 35.196.0.0/15
- 35.198.0.0/16
- 35.199.0.0/17
- 35.199.128.0/18
- 35.200.0.0/13
- 35.208.0.0/12

Result:
- 34.0.0.0/9
- 34.128.0.0/10
- 35.192.0.0/14
- 35.196.0.0/15
- 35.198.0.0/16
- 35.199.0.0/17
- 35.199.128.0/18
- 35.200.0.0/13
- 35.208.0.0/12

Reason:
- We can only summarize 34.0.0.0/10 and 34.64.0.0/10 into 34.0.0.0/9 
- We cannot summarize the rest into any bigger subnets because 35.199.192.0/18 is not on the input list