package com.allstarlink.dashboard.module.metric.support;

import cn.hutool.core.convert.Convert;
import cn.hutool.core.map.MapUtil;
import cn.hutool.core.util.StrUtil;
import com.allstarlink.dashboard.framework.exception.BusinessException;
import org.springframework.stereotype.Component;

import javax.script.Bindings;
import javax.script.ScriptEngine;
import javax.script.ScriptEngineManager;
import javax.script.ScriptException;
import java.util.Map;

/**
 * 指标表达式计算器。
 *
 * @author Melody
 */
@Component
public class MetricExpressionEvaluator {

    public Double evaluate(String expression, Map<String, Double> variables) {
        // 1. 先校验表达式内容，避免脚本引擎收到空表达式。
        if (StrUtil.isBlank(expression)) {
            throw new BusinessException(MetricErrorCode.INVALID_METRIC_CONFIG, "metric expression cannot be blank");
        }

        // 2. 再使用 Nashorn 绑定变量执行表达式，统一派生和复合指标的计算方式。
        try {
            ScriptEngine engine = new ScriptEngineManager().getEngineByName("nashorn");
            Bindings bindings = engine.createBindings();
            if (MapUtil.isNotEmpty(variables)) {
                bindings.putAll(variables);
            }
            engine.eval("function NULLIF(a,b){return a===b?null:a;} function IFNULL(a,b){return a==null?b:a;}");
            Object result = engine.eval(expression, bindings);
            return result == null ? null : Convert.toDouble(result);
        } catch (ScriptException exception) {
            throw new BusinessException(MetricErrorCode.METRIC_EXECUTION_ERROR, "metric expression evaluate failed");
        }
    }
}
