<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/ScriptingFunctions/ApplyMap.htm -->
<!-- descargado: 2026-12-12 -->

# ApplyMap

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 ApplyMap Script function | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 
- Script and chart functions 
 
- Mapping functions 
 
 



 
 
 
 
1. 
 ApplyMap Script function
 Last updated: 2026-12-11 
 
The ApplyMap script function is used 
 for mapping the output of an expression to a previously loaded mapping table.

 
 Syntax:  

 
ApplyMap('map_name', 
 expression [ 
 , default_mapping ] )

 
 Return data type: dual

 
 Arguments:  

 
 Arguments 
 
 
 
 
 
 
 Argument 
 Description 
 
 
 
 
 
 map_name 
 
 
 
The name of a mapping table that has previously been created 
 through the mapping load or the mapping select statement. Its name must be enclosed by single, straight quotation marks. 

 Warning note If you use this function in a macro expanded variable and refer to a mapping table that does not exist, the function call fails and a field is not created. 
 
 
 
 
 expression 
 
 The expression, the 
 result of which should be mapped. 
 
 
 
 default_mapping 
 
 
 
If stated, this value will be used as a default value 
 if the mapping table does not contain a matching value for expression . 
 If not stated, the value of expression will be returned as is.

 
 
 
 
 Warning note The output field of ApplyMap should not have the same name as one of its input fields. This may cause unexpected results. Example not to use: ApplyMap('Map', A) as A . 
 
 Example:  

 
In this example we load a list of salespersons with a country code representing their country of residence. We use a table mapping a country code to a country to replace the country code with the country name. Only three countries are defined in the mapping table, other country codes are mapped to 'Rest of the world' .

 // Load mapping table of country codes:
map1:
mapping LOAD * 
Inline [
CCode, Country
Sw, Sweden
Dk, Denmark
No, Norway
] ;

// Load list of salesmen, mapping country code to country
// If the country code is not in the mapping table, put Rest of the world
Salespersons:
LOAD *, 
ApplyMap('map1', CCode,'Rest of the world') As Country 
Inline [
CCode, Salesperson 
Sw, John
Sw, Mary
Sw, Per 
Dk, Preben
Dk, Olle
No, Ole 
Sf, Risttu
] ;

// We don't need the CCode anymore
Drop Field 'CCode'; 
 
The resulting table (Salespersons) looks like this:

 
 Resulting table 
 
 
 
 
 Salesperson 
 Country 
 
 
 
 
 
 
 John 
 Sweden 
 
 
 Mary 
 Sweden 
 
 
 Per 
 Sweden 
 
 
 Preben 
 Denmark 
 
 
 Olle 
 Denmark 
 
 
 Ole 
 Norway 
 
 
 Risttu 
 Rest of the world 
 
 
 
 
2. Learn more
  
 
 
- Mapping 
 
 
- Using quotation marks in the script 
 
 
 
 
 
2. Variable

 
A variable in Qlik Sense is a container storing a static value or a calculation, for example a numeric or alphanumeric value.

 
 See:   Using variables in expressions 

 
 
2. Field

 
A field contains values, loaded from a data source. At a basic level, a field corresponds to a column in a table. Fields are used to create dimensions and measures in visualizations.

 
 See : Fields 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
