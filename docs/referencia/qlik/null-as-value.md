<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Script/NullAsValue.htm -->
<!-- descargado: 2026-12-12 -->

# NullAsValue

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 NullAsValue | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 NullAsValue
 Last updated: 2026-12-11 
 
The NullAsValue statement specifies for which fields that NULL should be converted to a value.

 
 Syntax:  

 
 NullAsValue   *fieldlist 

 

 

 
By default, Qlik Sense considers NULL values to be missing or undefined 
 entities. However, certain database contexts imply that NULL values are 
 to be considered as special values rather than simply missing values. 
The fact that NULL values are normally not allowed to link to other NULL 
 values can be suspended by means of the NullAsValue 
 statement. 

 
The NullAsValue statement operates 
 as a switch and will operate on subsequent loading statements. It can be switched off again by means of the NullAsNull statement. 

 
 Arguments:  

 
 Arguments 
 
 
 
 
 Argument 
 Description 
 
 
 
 
 *fieldlist 
 A comma separated list of the fields for which NullAsValue should be turned on. Using * as field list indicates 
 all fields. The wildcard characters * and ? are allowed in field names. Quoting of field names may be necessary when wildcards are used. 
 
 
 
 
 Example:  

 
NullAsValue A,B;

 
Set NullValue = 'NULL';

 
LOAD A,B from x.csv;

 
2. Learn more
  
- NULL value handling 
- NullAsNull 
 
 
 
 
 
 
 
 
 
 
 
 
 


 
 
 
2.
