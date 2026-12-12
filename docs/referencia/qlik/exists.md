<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/ScriptingFunctions/Exists.htm -->
<!-- descargado: 2026-12-12 -->

# Exists

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 Exists Script function | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 
- Script and chart functions 
 
- Inter-record functions 
 
 



 
 
 
 
 
1. 
 Exists Script function
 Last updated: 2026-12-11 
 
 Exists() determines whether a specific field 
 value has already been loaded into the field in the data load script. The function returns TRUE  or FALSE , so it can be used in the where clause of a LOAD  statement or an IF statement.

 Information note You can also use Not Exists() to determine if a field value has not been loaded, but caution is recommended if you use Not Exists() in a where clause. The Exists() function tests both previously loaded tables and previously loaded values in the current table. So, only the first occurrence will be loaded. When the second occurrence is encountered, the value is already loaded. See the examples for more information. 
 
 Syntax:  

 
 Exists( field_name 
[, expr] ) 
 

 
 Return data type: Boolean

 
 Arguments:  

 
 Arguments 
 
 
 
 
 Argument 
 Description 
 
 
 
 
 
 field_name 
 
 
 

 The name of the field where you want to search for a value. You can use an explicit field name without quotes.

 
The field must already be loaded by the script. That means, you cannot refer to a field that is loaded in a clause further down in the script.

 
 
 
 
 expr 
 
 
 
The value that you want to check if it exists. You can use an explicit value or an expression that refers to one or several fields in the current load statement.

 Information note You cannot refer to fields that are not included in the current load statement. 
 
This argument is optional. If you omit it, the function will check if the value of field_name in the current record already exists.

 
 
 
 
 Examples and results: 
 
Example 1

 
 Exists 
 (Employee) 
 

 
Returns -1 ( True ) if the value of the field Employee in the current record 
 already exists in any previously read record containing that field. 

 
The statements Exists (Employee, Employee) and Exists (Employee) are equivalent. 

 
Example 2

 
 Exists(Employee, 
 'Bill') 
 

 
Returns -1 ( True ) if the field value 'Bill' is found in the current content of the field Employee . 

 
Example 3

 Employees:
LOAD * inline [
Employee|ID|Salary
Bill|001|20000
John|002|30000
Steve|003|35000
] (delimiter is '|');

Citizens:
Load * inline [
Employee|Address
Bill|New York
Mary|London
Steve|Chicago
Lucy|Madrid
Lucy|Paris
John|Miami
] (delimiter is '|') where Exists (Employee);

Drop Tables Employees; 
 
 

 
This results in a table that you can use in a table visualization using the dimensions Employee and Address .

 
The where clause, where Exists (Employee) , means only the names from the table Citizens that are also in Employees are loaded into the new table. The Drop statement removes the table Employees to avoid confusion.

 
 Results 
 
 
 
 
   
   
 
 
 
 
 Employee 
 Address 
 
 
 Bill 
 New York 
 
 
 John 
 Miami 
 
 
 Steve 
 Chicago 
 
 
 
 
Example 4

 Employees:
Load * inline [ 
Employee|ID|Salary
Bill|001|20000
John|002|30000
Steve|003|35000
] (delimiter is '|');
 
Citizens:
Load * inline [
Employee|Address
Bill|New York
Mary|London
Steve|Chicago
Lucy|Madrid
Lucy|Paris
John|Miami
] (delimiter is '|') where not Exists (Employee);
 
Drop Tables Employees; 
 
 

 
The where clause includes not : where not Exists (Employee) . 

 
This means that only the names from the table Citizens that are not in Employees are loaded into the new table. 

 
Note that there are two values for Lucy in the Citizens table, but only one is included in the result table. When you load the first row with the value Lucy , it is included in the Employee field. Hence, when the second line is checked, the value already exists.

 
 Results 
 
 
 
 
 Employee 
 Address 
 
 
 
 
 Mary 
 London 
 
 
 Lucy 
 Madrid 
 
 
 
 
Example 5

 
This example shows how to load all values.

 Employees:
Load Employee As Name;
LOAD * inline [
Employee|ID|Salary
Bill|001|20000
John|002|30000
Steve|003|35000
] (delimiter is '|');
 
Citizens:
Load * inline [
Employee|Address
Bill|New York
Mary|London
Steve|Chicago
Lucy|Madrid
Lucy|Paris
John|Miami
] (delimiter is '|') where not Exists (Name, Employee);
 
Drop Tables Employees; 
 
 

 
To be able to get all values for Lucy , two things were changed:

 
 
- 
 
A preceding load to the Employees table was inserted where Employee was renamed to Name .

 

Load Employee As Name;

 
 
- 
 
The Where condition in Citizens was changed to:

 
not Exists (Name, Employee).

 
 
 
This creates fields for Name and Employee . When the second row with Lucy is checked, it still does not exist in Name .

 
 Results 
 
 
 
 
 Employee 
 Address 
 
 
 
 
 Mary 
 London 
 
 
 Lucy 
 Madrid 
 
 
 Lucy 
 Paris 
 
 
 
 
 
 
 
 
2. Field

 
A field contains values, loaded from a data source. At a basic level, a field corresponds to a column in a table. Fields are used to create dimensions and measures in visualizations.

 
 See : Fields 

 
 
2. Visualization

 
Visualizations are charts, extensions, and other objects that visualize your data for exploration in a sheet.

 
 Similar terms : Chart

 
 See : Working with visualizations 

 
 
2. Dimension

 
3. In Analytics Services :

 
A dimension is an entity used to categorize data in a chart. For example, the slices in a pie chart or the bars of a bar chart represent individual values in a dimension. Dimensions are often a single field with discrete values, but can also be calculated in an expression.

 
 Similar terms : Category, group

 
 See : Data grouping with dimensions 

 
3. In Data Integration :

 
A dimension is a dataset in a data mart that forms part of the star schema. Dimension datasets hold the descriptive information for all related fields that are included in the fact table’s records. A few common examples of dimension datasets are Customer and Product. Since the data in a dimension dataset is often denormalized, dimension datasets have a large number of columns. 

 
 See : Creating and managing data marts 

 
 
2. Preceding load

 
A preceding load is a script construct that allows you to load from the following LOAD  or SELECT statement without specifying that source. Preceding loads are often faster than resident loads.

 
 See : Loading data from a previously loaded table 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
