<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Script/Connect.htm -->
<!-- descargado: 2026-12-12 -->

# Connect

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Connect | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

 Skip to main content 
 Skip to complementary content 

 

 
 
 Close 
 
 
 Loading SearchUnify's search 
 
 If you need assistance with your product, please contact Qlik Support. 
 Qlik Customer Portal 
 
 
 
 

 



 
 


 
 
 
 
 
 
 
 

 
 
 

 



 
 

 

 
 
 Leave your feedback here 
 
 
 
 
 
 
 

 
 
 
 
 

 

 
 Qlik Cloud 

 
- Analyzing data 
 
- Loading and modeling analytics data 
 
- Loading analytics data 
 
- Script syntax and chart functions 
 
- Script statements and keywords 
 
- Script regular statements 
 
 



 
 
 
 
1. 
 Connect
 Last updated: 2026-12-11 
 

 The CONNECT 
 statement is used to define access to a data connection. 
 

 Information note Qlik Cloud only supports the LIB CONNECT TO variant. The ODBC CONNECT TO , OLEDB CONNECT TO , and CUSTOM CONNECT TO variants are not supported in Qlik Cloud . For documentation related to variants only supported in Qlik Sense Client-Managed , see Connect . 
 
 Syntax:  

 
 LIB CONNECT TO   connection 

 
 Arguments:  

 
 Arguments 
 
 
 
 
 Argument 
 Description 
 
 
 
 
 connection 
 
 
The name of a data connection.

 
The syntax for a data connection in a space is (space_name):(connection_name) . 

 
You can specify a data connection in the current space with the syntax :(connection_name) .

 
If no space is specified, it will look for the connection in the space the application is in. For more information on syntax for spaces, see Connect to data sources in load scripts .

 
 
 
 
 
 Example 1:  

 
LIB CONNECT TO 'DataConnection';

 
The script looks for a connection named DataConnection in the user running the script's personal space.

 
 Example 2:  

 
LIB CONNECT TO 'Sales:DataConnection'

 
The script looks for a connection named DataConnection in a space called Sales .

 
2. Learn more
  
- To 
 
 
 
 
 
 
 
 
 
 
 
 


 
 
 
2.
