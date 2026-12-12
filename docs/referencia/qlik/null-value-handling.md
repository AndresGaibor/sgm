<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/null-value-handling.htm -->
<!-- descargado: 2026-12-12 -->

# Null value handling

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 NULL value handling | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 
- Loading and transforming data with scripting 
 
- Understanding script syntax and data structures 
 
 



 
 
 
 
1. 
 
 NULL value handling
 Last updated: 2026-12-11 
 
When no data can be produced for a certain field as a result of a database 
 query and/or a join between tables, the result is normally a NULL value. 

 
 
2. Overview

 
The Qlik Sense logic treats the following as real NULL values:

 
 
- 
 

 NULL values returned from an ODBC connection .

 
 
- 
 

 NULL values created as a result of a forced concatenation 
 of tables in the data load script .

 
 
- 
 

 NULL values created as a result of a join made in the 
data load script

 
 
- 
 

 NULL values created as a result of the generation of 
 field value combinations to be displayed in a table 

 
 
 Information note It is generally impossible to use these NULL values for associations 
 and selections except 
 when the NullAsValue 
 statement is being employed. 
 
For more information about NullAsValue , see NullAsValue .

 
Text files per definition cannot 
 contain NULL values. 

 
2. Associating/selecting NULL values from ODBC 

 
It is possible to associate and/or select NULL values from an ODBC 
data source. For this purpose a script variable has been defined. 
The following syntax can be used:

 
 SET NULLDISPLAY=<sym>;

 
The symbol <sym> will substitute all NULL values from the ODBC data source on the lowest level of data input. <sym> may be any 
 string. 

 
In order to reset this functionality to the default interpretation, 
use the following syntax:

 
SET NULLDISPLAY=;

 Information note The use of NULLDISPLAY only affects data from an ODBC data source. 
 
If you wish to have the Qlik Sense logic interpret NULL values returned 
 from an ODBC connection as an empty string, add the following to your 
 script before any SELECT statement:

 
SET NULLDISPLAY=";

 Information note Here '' is actually two single quotation marks without anything in between. 
 
For more information about NullDisplay , see NullDisplay .

 
2. Creating NULL values from text files

 
It is possible to define a symbol, which when it occurs in a text file 
 or an inline clause will be interpreted 
 as a real NULL value. Use the following statement:

 
 SET NULLINTERPRET =<sym>;

 
The symbol <sym> is to be interpreted as NULL . <sym> may 
 be any string. 

 
In order to reset this functionality to the default interpretation, 
 use:

 
 SET NULLINTERPRET =;

 Information note The use of NULLINTERPRET 
 only affects data from text files and inline clauses. 
 
For more information about NullInterpret , see NullInterpret .

 
2. Propagation of NULL values in expressions

 

 NULL values will propagate through an expression according to a few 
 logical and quite reasonable rules. 

 
3. Functions

 
The general rule is that functions return NULL when the parameters fall 
 outside the range for which the function is defined. 

 
 Examples 
 
 
 
 
 Expression 
 Result 
 
 
 
 
 
 asin(2)
 
 
 returns NULL 
 
 
 
 log(-5)
 
 
 returns NULL 
 
 
 
 round(A,0)
 
 
 returns NULL 
 
 
 
 
As a result of the above follows that functions generally return NULL 
 when any of the parameters necessary for the evaluation are NULL . 

 
 Examples 
 
 
 
 
 Expression 
 Result 
 
 
 
 
 
 sin(NULL) 
 
 returns NULL 
 
 
 
 chr(NULL) 
 
 returns NULL 
 
 
 
 if(NULL, 
 A, B) 
 
 returns B 
 
 
 
 if(True, 
 NULL, A) 
 
 returns NULL 
 
 
 
 if(True, 
 A, NULL) 
 
 returns A 
 
 
 
 
The exception to the second rule are logical functions testing for type. 

 
 Examples 
 
 
 
 
 Expression 
 Result 
 
 
 
 
 
 isnull(NULL)
 
 
 returns True (-1) 
 
 
 
 isnum(NULL)
 
 
 returns False (0) 
 
 
 
 
3. Arithmetic and string operators

 
If NULL is encountered on any side of these operators NULL is returned. 

 
 Examples 
 
 
 
 
 Expression 
 Result 
 
 
 
 
 A + NULL
 
 returns NULL
 
 
 
 A - NULL
 
 returns NULL
 
 
 
 A / NULL
 
 returns NULL
 
 
 
 A * NULL
 
 returns NULL
 
 
 
 
 NULL
 / A 
 returns NULL
 
 
 
 0 / NULL
 
 returns NULL
 
 
 
 0 * NULL
 
 returns NULL
 
 
 
 A & NULL
 
 returns A 
 
 
 
 
3. Relational operators

 
If NULL is encountered on any side of relational operators special rules 
 apply. 

 
 Examples 
 
 
 
 
 Expression 
 Result 
 
 
 
 
 
 NULL
 (any relation operator) NULL
 
 returns NULL
 
 
 
 A <> NULL
 
 returns True (-1) 
 
 
 A < NULL
 
 returns False (0) 
 
 
 A <= NULL
 
 returns False (0) 
 
 
 A = NULL
 
 returns False (0) 
 
 
 A >= NULL
 
 returns False (0) 
 
 
 A > NULL
 
 returns False (0) 
 
 
 
 
 
 
2. Field

 
A field contains values, loaded from a data source. At a basic level, a field corresponds to a column in a table. Fields are used to create dimensions and measures in visualizations.

 
 See : Fields 

 
 
2. Data connection

 
3. In Analytics Services :

 
Data connections are used to load data from external data sources into Qlik Cloud for the purpose of creating analytics, in the form of applications and scripts. Data connections can load data from databases and remotely stored files.

 
 See: Adding and managing your analytics data 

 
3. In Data Integration :

 
Data connections are used to let data tasks access data sources, and external storage and cloud data warehouses used in a data project.

 
 See: Setting up connections to data sources 

 
 
2. Load script

 
The load script is a sequence of statements that defines what data to load and how to link the different loaded tables. It can be generated with the Data manager , or with the Data load editor , where it also can be viewed and edited.

 
 Similar terms : Script

 
 See : Loading and transforming data with scripting 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
