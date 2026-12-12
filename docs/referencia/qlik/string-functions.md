<!-- url: https://help.qlik.com/en-US/cloud-services/Subsystems/Hub/Content/Sense_Hub/Scripting/StringFunctions/string-functions.htm -->
<!-- descargado: 2026-12-12 -->

# String functions

- 

 


 -->
 
 
 Chat now 


 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 
 


 String functions | Qlik Cloud Help 
 
 
 
 
 
 
 
 

 
 
 


 

 
 


 
 
 
 
 



 
 
 
 

 
 
 


 
 
 
 

 
 

 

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
 
 



 
 
 
 Expand/Collapse all 
1. 
 String functions
 Last updated: 2026-12-11 
 
This section describes functions for handling and manipulating strings.

 
All functions can be used in both the data load script and in chart expressions, except for Evaluate which can only be used in the data load script.

 

 Use the drop-down on each function to see a brief description and the syntax of each function. Click the function name in the syntax description for further details. 
 

 Capitalize 
 

 Capitalize() function converts the first character of each word in a text string to uppercase and converts all other characters to lowercase. 
 

 
 Capitalize (text)

 
 Chr 
 

 Chr() returns the Unicode character corresponding to the input integer, also known as a code point. 
 

 
 Chr ( int ) 

 
 CountRegEx 
 

 CountRegEx() returns the number of occurrences of the specified regular expression pattern in the input string text. If there is no match, 0 is returned.

 
 
 CountRegEx (text, regex)

 
 Evaluate 
 
 Evaluate() finds if the input text string can be evaluated as a valid Qlik Sense expression, and if so, returns the value of the expression as a string. If the input string
 is not a valid expression, NULL is returned. 

 
 Evaluate (expression_text)

 
 ExtractRegEx 
 

 ExtractRegEx() extracts text from an input string expression using the specified regular expression pattern. The function returns a null value if no matches are found.

 
 
 ExtractRegEx (text, regex [, field_no])

 
 ExtractRegExGroup 
 

 ExtractRegExGroup() extracts text from an input string expression using the composite regular expression pattern that is specified. When using the function, specify the group to use within the composite regex. The function returns a null value if no matches are found.

 
 
 ExtractRegExGroup (text, regex, group [, field_no])

 
 FindOneOf 
 
 FindOneOf() searches a string to find the position of the occurrence of any character from a set of provided characters. The position of the Nth occurrence of any character from the search set is returned where N is the optional third parameter of the function. If no third parameter is supplied, the first occurrence is returned. If no match is found, 
 0 is returned. 

 
 FindOneOf (text, char_set[, count])

 
 Hash128 
 

 Hash128() returns a 128-bit hash value of the combined input expression values. The result is a 22-character string. 
 

 
 Hash128 (expr{, expression})

 
 Hash160 
 

 Hash160() returns 
 a 160-bit hash value of the combined input expression values. The result is a 27-character string. 
 

 
 Hash160 (expr{, expression})

 
 Hash256 
 

 Hash256() returns a 256-bit hash value of the combined input expression values. The result is a 43-character string. 
 

 
 Hash256 (expr{, expression})

 
 Index 
 
 Index() searches a string to find the starting position of 
 the nth occurrence of a provided substring. An optional third argument provides the value of n, which is 1 if omitted. A negative value searches from the end of the string. The positions in the string are numbered left to right from 
 1 and up. 

 
 Index (text, substring[, count])

 
 IndexRegEx 
 

 IndexRegEx() searches the input string and returns the starting position of the nth occurrence of the specified regular expression pattern. An optional third argument count provides the value of n, which is 1 if omitted. The positions in the string are numbered left to right from 1 and up. If no match is found, the function returns 0.

 
 
 IndexRegEx (text, regex [, count])

 
 IndexRegExGroup 
 

 ExtractRegExGroup() extracts text from an input string expression using the composite regular expression pattern that is specified. When using the function, specify the group to use within the composite regex. The function returns a null value if no matches are found.

 
 
 IndexRegExGroup (text, regex, group [, count])

 
 IsJson 
 
 IsJson() tests whether a specified string contains valid JSON (JavaScript Object Notation) data. You can also validate a specific JSON data type.
 

 
 IsJson (json [, type])

 
 IsRegEx 
 

 IsRegEx() returns whether the specified text is a valid regular expression.

 
 
 IsRegEx (expr [, debug)

 
 JsonGet 
 
 JsonGet() returns the path of a JSON (JavaScript Object Notation) data string. The data must be valid JSON but can contain extra spaces or newlines.
 

 
 JsonGet (json, path)

 
 JsonSet 
 
 JsonSet() modifies a string containing JSON (JavaScript Object Notation) data. It can set or insert a JSON value with the new location specified by the path. The data must be valid JSON but can contain extra spaces or newlines.
 

 
 JsonSet (json, path, value)

 
 KeepChar 
 

 KeepChar() returns a string consisting of any of the characters in the first string that match the characters in the second string. This function is case-sensitive. 
 

 
 KeepChar (text, keep_chars)

 
 Left 
 
 Left() returns a string consisting of the first (leftmost) characters of the input string, where the number of characters is determined by the second argument. 

 
 Left ( text, count ) 

 
 Len 
 
 Len() returns the length of the input string. 

 
 Len ( text ) 

 
 LevenshteinDist 
 
 
 LevenshteinDist() returns the Levenshtein distance between two strings. It is defined as the minimum number of single-character edits (insertions, deletions, or substitutions) required to change one string into the other.
The function is useful for fuzzy string comparisons.

 
 LevenshteinDist ( text1, text2 ) 

 
 Lower 
 
 Lower() converts all the characters in the input string to lower case.

 
 Lower (text)

 
 LTrim 
 
 LTrim() returns the input string trimmed of any leading spaces.

 
 LTrim ( text ) 
 

 
 MatchRegEx 
 

 MatchRegEx() compares an input string ( text ) with one or more regular expressions ( regex ). It returns the numeric location of the regular expression patterns that match. Returns a match response only if the evaluation of the regular expression matches the entire text input. If no matches are found, the function returns 0. 

 
 
 MatchRegEx (text, regex1 [ , regex2,...regexN])

 
 Mid 
 
 Mid() returns the part of the input string starting at the position of the character defined by the second argument, 'start', and returning the number of characters defined by the third argument, 'count'. If 'count' is omitted, the rest of the input string is returned. The first character in the input string is numbered 1.

 
 Mid (text, start[, count])

 
 Ord 
 

 Ord() returns the numeric (ASCII or Unicode ) value of the first character of a string. This function is useful to evaluate or compare strings based on their underlying character codes, for example, when sorting or filtering strings with non-standard characters. 
 

 
 Ord ( text ) 

 
 PurgeChar 
 
 PurgeChar() returns a string consisting of the characters contained in the input string ('text'), excluding any that appear in the second argument ('remove_chars').

 
 PurgeChar (text, remove_chars)

 
 Repeat 
 
 Repeat() forms a string consisting of the input string 
 repeated the number of times defined by the second argument.

 
 Repeat (text[, repeat_count])

 
 Replace 
 
 Replace() returns a string after replacing all occurrences of a given substring 
 within the input string with another 
 substring. The function is non-recursive and works from left to right. 

 
 Replace (text, from_str, to_str)

 
 ReplaceRegEx 
 

 ReplaceRegEx() returns a string after replacing one or more matches
 between an input string and a specified regular expression pattern. The text that replaces the matching text is specified in the to_str argument. The function works from left to right, but if you specify a negative occurrence value, the functions reads from right to left.

 
 
 ReplaceRegEx (text, regex, to_str [, occurrence])

 
 ReplaceRegExGroup 
 

 ReplaceRegExGroup() returns a string after replacing one or more matches
 between an input string and the composite regular expression pattern that is specified. The text that replaces the matching text is specified in the to_str argument. The function works from left to right, but if you specify a negative occurrence value, the function reads from right to left.

 
 
 ReplaceRegExGroup (text, regex, to_str, group [, occurrence])

 
 Right 
 
 Right() returns a string consisting of the last (rightmost) 
 characters of the input string, where the number of characters is determined by the second argument.

 
 Right ( text, count ) 

 
 RTrim 
 
 RTrim() returns the input string trimmed of any trailing spaces. 

 
 RTrim (text)

 
 SubField 
 
 SubField() is used to extract substring components from a parent string field, where the original record fields consist of two or more parts separated by a delimiter. 

 
 SubField (text, 
delimiter[, field_no ])

 
 SubFieldRegEx 
 

 SubFieldRegEx() extracts text from an input string expression, using the specified regular expression pattern as a delimiter. The function returns a null value if no matches are found.

 
 
 SubFieldRegEx (text, regex_delimiter [, field_no])

 
 SubStringCount 
 
 SubStringCount() returns 
 the number of occurrences of the specified substring in the input string text. 
If there is no match, 0 is returned.

 
 SubStringCount (text, substring)

 
 TextBetween 
 
 TextBetween() returns the text in the input string that occurs between the characters specified as delimiters. 

 
 TextBetween (text, 
delimiter1, delimiter2[, n])

 
 Trim 
 
 Trim() returns the input string trimmed of any leading and trailing 
 spaces.

 
 Trim (text)

 
 Upper 
 
 Upper() converts all the characters in the input string to upper case for all text characters in the expression. Numbers and symbols are ignored. 

 
 Upper (text)

 
 
 
 
2. Load script

 
The load script is a sequence of statements that defines what data to load and how to link the different loaded tables. It can be generated with the Data manager , or with the Data load editor , where it also can be viewed and edited.

 
 Similar terms : Script

 
 See : Loading and transforming data with scripting 

 
 
 
 
 
 
 
 
 
 


 
 
 
2.
