<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Script/SQL.htm -->
<!-- descargado: 2026-12-12 -->

# SQL

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 SQL | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 SQL
 Last updated: 2026-12-11 
 
The SQL statement allows you to send an arbitrary SQL command through an 
 ODBC or OLE DB connection.

 
 Syntax:  

 
 SQL sql_command

 

 

 
Sending SQL statements which update the database will return an error 
 if Qlik Sense has opened the ODBC connection in read-only mode. 

 
The syntax:

 
SQL SELECT * from tab1;

 
is allowed, and is the preferred syntax for SELECT , 
 for reasons of consistency. The SQL prefix will, however, remain optional 
 for SELECT statements. 

 
 Arguments:  

 
 
 
 
 
 
 
 Argument 
 Description 
 
 
 
 
 sql_command 
 
 A valid SQL command. 
 
 
 
 
 Example 1:  

 
SQL leave;

 
 Example 2:  

 
SQL Execute <storedProc>;

 
2. Learn more
  
- Select 
 
 
 
 
2. Data connection

 
3. In Analytics Services :

 
Data connections are used to load data from external data sources into Qlik Cloud for the purpose of creating analytics, in the form of applications and scripts. Data connections can load data from databases and remotely stored files.

 
 See: Adding and managing your analytics data 

 
3. In Data Integration :

 
Data connections are used to let data tasks access data sources, and external storage and cloud data warehouses used in a data project.

 
 See: Setting up connections to data sources 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
