#pragma once

#include <cctype>
#include <cmath>
#include <cstdint>
#include <initializer_list>
#include <iomanip>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace traffic::json {

enum class Type {
    Null,
    Bool,
    Number,
    String,
    Array,
    Object
};

class Value {
public:
    using Array = std::vector<Value>;
    using Object = std::map<std::string, Value>;

    Value() : type_(Type::Null) {}
    Value(std::nullptr_t) : type_(Type::Null) {}
    Value(bool b) : type_(Type::Bool), bool_val_(b) {}
    Value(int i) : type_(Type::Number), num_val_(static_cast<double>(i)) {}
    Value(int64_t i) : type_(Type::Number), num_val_(static_cast<double>(i)) {}
    Value(size_t i) : type_(Type::Number), num_val_(static_cast<double>(i)) {}
    Value(double d) : type_(Type::Number), num_val_(d) {}
    Value(const char* s) : type_(Type::String), str_val_(s ? s : "") {}
    Value(std::string s) : type_(Type::String), str_val_(std::move(s)) {}
    Value(Array arr) : type_(Type::Array), arr_val_(std::move(arr)) {}
    Value(Object obj) : type_(Type::Object), obj_val_(std::move(obj)) {}

    static Value array() { return Value(Array{}); }
    static Value array(std::initializer_list<Value> items) { return Value(Array(items)); }
    static Value object() { return Value(Object{}); }

    Type type() const { return type_; }
    bool is_null() const { return type_ == Type::Null; }
    bool is_bool() const { return type_ == Type::Bool; }
    bool is_number() const { return type_ == Type::Number; }
    bool is_string() const { return type_ == Type::String; }
    bool is_array() const { return type_ == Type::Array; }
    bool is_object() const { return type_ == Type::Object; }

    bool as_bool(bool fallback = false) const {
        return type_ == Type::Bool ? bool_val_ : fallback;
    }

    double as_double(double fallback = 0.0) const {
        return type_ == Type::Number ? num_val_ : fallback;
    }

    int as_int(int fallback = 0) const {
        return type_ == Type::Number ? static_cast<int>(std::llround(num_val_)) : fallback;
    }

    int64_t as_int64(int64_t fallback = 0) const {
        return type_ == Type::Number ? static_cast<int64_t>(std::llround(num_val_)) : fallback;
    }

    const std::string& as_string() const {
        static const std::string empty;
        return type_ == Type::String ? str_val_ : empty;
    }

    std::string as_string_or(const std::string& fallback) const {
        return type_ == Type::String ? str_val_ : fallback;
    }

    const Array& as_array() const {
        static const Array empty;
        return type_ == Type::Array ? arr_val_ : empty;
    }

    Array& as_array_mut() {
        if (type_ != Type::Array) {
            type_ = Type::Array;
            arr_val_.clear();
        }
        return arr_val_;
    }

    const Object& as_object() const {
        static const Object empty;
        return type_ == Type::Object ? obj_val_ : empty;
    }

    Object& as_object_mut() {
        if (type_ != Type::Object) {
            type_ = Type::Object;
            obj_val_.clear();
        }
        return obj_val_;
    }

    bool contains(const std::string& key) const {
        return type_ == Type::Object && obj_val_.find(key) != obj_val_.end();
    }

    const Value& get(const std::string& key) const {
        static const Value null_val;
        if (type_ != Type::Object) return null_val;
        auto it = obj_val_.find(key);
        return it != obj_val_.end() ? it->second : null_val;
    }

    Value& operator[](const std::string& key) {
        if (type_ != Type::Object) {
            type_ = Type::Object;
            obj_val_.clear();
        }
        return obj_val_[key];
    }

    void push_back(Value v) {
        if (type_ != Type::Array) {
            type_ = Type::Array;
            arr_val_.clear();
        }
        arr_val_.push_back(std::move(v));
    }

    std::string dump() const {
        std::ostringstream oss;
        dump_to(oss);
        return oss.str();
    }

    static Value parse(const std::string& input) {
        size_t pos = 0;
        Value v = parse_value(input, pos);
        skip_ws(input, pos);
        if (pos != input.size()) {
            throw std::runtime_error("Trailing characters in JSON input");
        }
        return v;
    }

private:
    Type type_ = Type::Null;
    bool bool_val_ = false;
    double num_val_ = 0.0;
    std::string str_val_;
    Array arr_val_;
    Object obj_val_;

    static void escape_string(std::ostringstream& oss, const std::string& s) {
        oss << '"';
        for (unsigned char c : s) {
            switch (c) {
                case '"': oss << "\\\""; break;
                case '\\': oss << "\\\\"; break;
                case '\b': oss << "\\b"; break;
                case '\f': oss << "\\f"; break;
                case '\n': oss << "\\n"; break;
                case '\r': oss << "\\r"; break;
                case '\t': oss << "\\t"; break;
                default:
                    if (c < 0x20) {
                        oss << "\\u00"
                            << std::hex << std::setw(2) << std::setfill('0')
                            << static_cast<int>(c) << std::dec;
                    } else {
                        oss << static_cast<char>(c);
                    }
                    break;
            }
        }
        oss << '"';
    }

    void dump_to(std::ostringstream& oss) const {
        switch (type_) {
            case Type::Null:
                oss << "null";
                break;
            case Type::Bool:
                oss << (bool_val_ ? "true" : "false");
                break;
            case Type::Number:
                if (!std::isfinite(num_val_)) {
                    oss << "0";
                } else {
                    double intpart = 0.0;
                    if (std::modf(num_val_, &intpart) == 0.0 &&
                        num_val_ >= -9007199254740991.0 &&
                        num_val_ <= 9007199254740991.0) {
                        oss << static_cast<int64_t>(intpart);
                    } else {
                        oss << std::setprecision(6) << std::fixed << num_val_;
                        // Trim trailing zeros cleanly? Keep clean fixed or default precision:
                    }
                }
                break;
            case Type::String:
                escape_string(oss, str_val_);
                break;
            case Type::Array:
                oss << '[';
                for (size_t i = 0; i < arr_val_.size(); ++i) {
                    if (i > 0) oss << ',';
                    arr_val_[i].dump_to(oss);
                }
                oss << ']';
                break;
            case Type::Object:
                oss << '{';
                bool first = true;
                for (const auto& kv : obj_val_) {
                    if (!first) oss << ',';
                    first = false;
                    escape_string(oss, kv.first);
                    oss << ':';
                    kv.second.dump_to(oss);
                }
                oss << '}';
                break;
        }
    }

    static void skip_ws(const std::string& s, size_t& pos) {
        while (pos < s.size() && std::isspace(static_cast<unsigned char>(s[pos]))) {
            ++pos;
        }
    }

    static Value parse_value(const std::string& s, size_t& pos) {
        skip_ws(s, pos);
        if (pos >= s.size()) {
            throw std::runtime_error("Unexpected end of JSON");
        }
        char c = s[pos];
        if (c == '{') return parse_object(s, pos);
        if (c == '[') return parse_array(s, pos);
        if (c == '"') return Value(parse_string(s, pos));
        if (c == 't') {
            if (s.compare(pos, 4, "true") == 0) {
                pos += 4;
                return Value(true);
            }
            throw std::runtime_error("Invalid literal in JSON");
        }
        if (c == 'f') {
            if (s.compare(pos, 5, "false") == 0) {
                pos += 5;
                return Value(false);
            }
            throw std::runtime_error("Invalid literal in JSON");
        }
        if (c == 'n') {
            if (s.compare(pos, 4, "null") == 0) {
                pos += 4;
                return Value(nullptr);
            }
            throw std::runtime_error("Invalid literal in JSON");
        }
        if (c == '-' || std::isdigit(static_cast<unsigned char>(c))) {
            return parse_number(s, pos);
        }
        throw std::runtime_error("Unexpected token in JSON");
    }

    static std::string parse_string(const std::string& s, size_t& pos) {
        if (s[pos] != '"') throw std::runtime_error("Expected string");
        ++pos;
        std::string out;
        while (pos < s.size()) {
            char c = s[pos++];
            if (c == '"') return out;
            if (c == '\\') {
                if (pos >= s.size()) throw std::runtime_error("Unterminated escape");
                char esc = s[pos++];
                switch (esc) {
                    case '"': out.push_back('"'); break;
                    case '\\': out.push_back('\\'); break;
                    case '/': out.push_back('/'); break;
                    case 'b': out.push_back('\b'); break;
                    case 'f': out.push_back('\f'); break;
                    case 'n': out.push_back('\n'); break;
                    case 'r': out.push_back('\r'); break;
                    case 't': out.push_back('\t'); break;
                    case 'u': {
                        if (pos + 4 > s.size()) throw std::runtime_error("Invalid \\u escape");
                        unsigned int cp = std::stoul(s.substr(pos, 4), nullptr, 16);
                        pos += 4;
                        if (cp < 0x80) {
                            out.push_back(static_cast<char>(cp));
                        } else if (cp < 0x800) {
                            out.push_back(static_cast<char>(0xC0 | (cp >> 6)));
                            out.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
                        } else {
                            out.push_back(static_cast<char>(0xE0 | (cp >> 12)));
                            out.push_back(static_cast<char>(0x80 | ((cp >> 6) & 0x3F)));
                            out.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
                        }
                        break;
                    }
                    default:
                        throw std::runtime_error("Unknown escape sequence");
                }
            } else {
                out.push_back(c);
            }
        }
        throw std::runtime_error("Unterminated string");
    }

    static Value parse_number(const std::string& s, size_t& pos) {
        size_t start = pos;
        if (s[pos] == '-') ++pos;
        if (pos >= s.size() || !std::isdigit(static_cast<unsigned char>(s[pos]))) {
            throw std::runtime_error("Invalid number");
        }
        while (pos < s.size() && std::isdigit(static_cast<unsigned char>(s[pos]))) ++pos;
        if (pos < s.size() && s[pos] == '.') {
            ++pos;
            if (pos >= s.size() || !std::isdigit(static_cast<unsigned char>(s[pos]))) {
                throw std::runtime_error("Invalid decimal number");
            }
            while (pos < s.size() && std::isdigit(static_cast<unsigned char>(s[pos]))) ++pos;
        }
        if (pos < s.size() && (s[pos] == 'e' || s[pos] == 'E')) {
            ++pos;
            if (pos < s.size() && (s[pos] == '+' || s[pos] == '-')) ++pos;
            if (pos >= s.size() || !std::isdigit(static_cast<unsigned char>(s[pos]))) {
                throw std::runtime_error("Invalid exponent in number");
            }
            while (pos < s.size() && std::isdigit(static_cast<unsigned char>(s[pos]))) ++pos;
        }
        double val = std::stod(s.substr(start, pos - start));
        return Value(val);
    }

    static Value parse_array(const std::string& s, size_t& pos) {
        ++pos; // '['
        Array arr;
        skip_ws(s, pos);
        if (pos < s.size() && s[pos] == ']') {
            ++pos;
            return Value(std::move(arr));
        }
        while (true) {
            arr.push_back(parse_value(s, pos));
            skip_ws(s, pos);
            if (pos >= s.size()) throw std::runtime_error("Unterminated array");
            if (s[pos] == ']') {
                ++pos;
                return Value(std::move(arr));
            }
            if (s[pos] != ',') throw std::runtime_error("Expected ',' in array");
            ++pos;
        }
    }

    static Value parse_object(const std::string& s, size_t& pos) {
        ++pos; // '{'
        Object obj;
        skip_ws(s, pos);
        if (pos < s.size() && s[pos] == '}') {
            ++pos;
            return Value(std::move(obj));
        }
        while (true) {
            skip_ws(s, pos);
            if (pos >= s.size() || s[pos] != '"') {
                throw std::runtime_error("Expected object key string");
            }
            std::string key = parse_string(s, pos);
            skip_ws(s, pos);
            if (pos >= s.size() || s[pos] != ':') {
                throw std::runtime_error("Expected ':' after key");
            }
            ++pos;
            obj[key] = parse_value(s, pos);
            skip_ws(s, pos);
            if (pos >= s.size()) throw std::runtime_error("Unterminated object");
            if (s[pos] == '}') {
                ++pos;
                return Value(std::move(obj));
            }
            if (s[pos] != ',') throw std::runtime_error("Expected ',' in object");
            ++pos;
        }
    }
};

} // namespace traffic::json
