<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/ScriptControlStatements/Call.htm -->
<!-- descargado: 2026-12-12 -->

# Call

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Call | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

 Skip to main content 

 

 
 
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
 
- Script control statements 
 
 



 
 
 
 
1. 
 Call
 Last updated: 2026-12-11 
 
The call control statement calls 
 a subroutine which must be defined by a previous sub 
 statement. 

 
 Syntax:  

 
 Call   name ( [ paramlist ] ) 

 

 

 
 Arguments:  

 
 Arguments 
 
 
 
 
 Argument 
 Description 
 
 
 
 
 
 name 
 
 The name of the subroutine. 
 
 
 
 paramlist 
 
 A comma separated list of the actual parameters 
 to be sent to the subroutine. Each item in the list may be a field name, 
 a variable , or an arbitrary expression. 
 
 
 
 
The subroutine called by a call 
 statement must be defined by a sub 
 encountered earlier during script execution. 

 
Parameters are copied into the subroutine and, if the parameter in the 
 call statement is a variable and not an expression, 
 copied back out again upon exiting the subroutine. 

 
 Limitations:  

 
 
- 
 
Since the call statement is 
 a control statement and as such is ended with either a semicolon or end-of-line, 
 it must not cross a line boundary. 

 
 
- 
 
When you define a subroutine with Sub..end sub inside a control statement, for example if..then , you can only call the subroutine from within the same control statement.

 
 
 
 Example:  

 
This example lists all Qlik related files in a folder and its subfolders, and stores file information in a table. It is assumed that you have created a data connection named Applications to the folder .

 
The DoDir subroutine is called with the reference to the folder, 'lib://Applications' , as parameter. Inside the subroutine, there is a recursive call, Call DoDir (Dir) , that makes the function look for files recursively in subfolders.

 sub DoDir (Root)
 For Each Ext in 'qvw', 'qvo', 'qvs', 'qvt', 'qvd', 'qvc', 'qvf'
 For Each File in filelist (Root&'\*.' &Ext)
 LOAD
 '$(File)' as Name, 
 FileSize( '$(File)' ) as Size, 
 FileTime( '$(File)' ) as FileTime
 autogenerate 1;
 Next File
 Next Ext 
 For Each Dir in dirlist (Root&'\*' )
 Call DoDir (Dir)
 Next Dir
End Sub

Call DoDir ('lib://Applications') 
 
 
 
2. Field

 
A field contains values, loaded from a data source. At a basic level, a field corresponds to a column in a table. Fields are used to create dimensions and measures in visualizations.

 
 See : Fields 

 
 
2. Variable

 
A variable in Qlik Sense is a container storing a static value or a calculation, for example a numeric or alphanumeric value.

 
 See:   Using variables in expressions 

 
 
2. Data connection

 
3. In Analytics Services :

 
Data connections are used to load data from external data sources into Qlik Cloud for the purpose of creating analytics, in the form of applications and scripts. Data connections can load data from databases and remotely stored files.

 
 See: Adding and managing your analytics data 

 
3. In Data Integration :

 
Data connections are used to let data tasks access data sources, and external storage and cloud data warehouses used in a data project.

 
 See: Setting up connections to data sources 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
