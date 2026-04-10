*** Settings ***
Library    RequestsLibrary
Library    Collections

Suite Setup    Create Session    fastapi    http://localhost:8000

*** Test Cases ***
Health Check
    ${response}=    GET On Session    fastapi    /health    expected_status=200
    Status Should Be    200    ${response}
    Dictionary Should Contain Value    ${response.json()}    ok

Analyze Endpoint Valid Payload
    &{data}=    Create Dictionary    text=Hello this is a valid payload    user_id=robot    destination=localhost
    ${response}=    POST On Session    fastapi    /analyze    json=${data}    expected_status=200
    Status Should Be    200    ${response}
    ${json}=    Set Variable    ${response.json()}
    Dictionary Should Contain Item    ${json}    action    ALLOWED

Analyze Endpoint Excessive Payload Size
    ${large_string}=    Evaluate    "A" * 15000
    &{data}=    Create Dictionary    text=${large_string}    user_id=robot
    ${response}=    POST On Session    fastapi    /analyze    json=${data}    expected_status=422
    Status Should Be    422    ${response}
