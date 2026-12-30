package com.pixsion.priorauth.web;

import java.util.Map;

public record ApiError(String message, Map<String, String> fields) {}
