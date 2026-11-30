#lang racket
;; ============================================================
;; VOYAMESH SYSTEMS — DSL #2 — Itinerary Rules DSL
;; ============================================================
;;
;; Submission copy for Step 8 ("Two DrRacket Files").
;; Represents the rules the Change Engine checks before an itinerary edit
;; (no overlaps, max activities per day, free time, budget reserve, protected plans).
;;
;; How to use in DrRacket:
;;   Open this file and press Run  -> runs the example program and
;;                                    prints the result and its JSON.
;;   raco test DSL_2.rkt            -> runs the rackunit tests below.
;;
;; The web application uses the identical interpreter in
;; racket/itinerary_rules_dsl.rkt (tests/test_prototypes.py checks they match).
;; ============================================================

(require json)

(provide
 interpret-itinerary-rules
 rules->json)


;; ============================================================
;; VOYAMESH ITINERARY RULES DSL
;; ============================================================
;;
;; This domain-specific language describes rules that Voyamesh
;; should consider when modifying an itinerary.
;;
;; Example:
;;
;; (itinerary-rules
;;   (no-overlap)
;;   (max-daily-activities 4)
;;   (keep-free-time 2)
;;   (budget-limit 300)
;;   (protect "Colosseum Tour"))
;;
;; The interpreter validates these rules and converts them into
;; structured data that the Voyamesh Change Engine can use.
;; ============================================================


;; ============================================================
;; HELPERS
;; ============================================================

(define (valid-nonnegative-number? value)
  (and
   (number? value)
   (>= value 0)))


(define (valid-positive-integer? value)
  (and
   (integer? value)
   (> value 0)))


(define (rule-name rule)

  (if
   (and
    (list? rule)
    (not (empty? rule))
    (symbol? (first rule)))

   (first rule)

   (error
    'itinerary-rules
    "invalid itinerary rule")))


(define (find-rule name rules)

  (findf
   (lambda (rule)
     (equal?
      (rule-name rule)
      name))
   rules))


(define (find-rules name rules)

  (filter
   (lambda (rule)
     (equal?
      (rule-name rule)
      name))
   rules))


;; ============================================================
;; INDIVIDUAL RULE PARSERS
;; ============================================================

(define (parse-no-overlap rule)

  (unless
      (= (length rule) 1)

    (error
     'itinerary-rules
     "no-overlap does not accept a value"))

  #t)


(define (parse-max-daily-activities rule)

  (unless
      (= (length rule) 2)

    (error
     'itinerary-rules
     "max-daily-activities requires exactly one value"))

  (define value
    (second rule))

  (unless
      (valid-positive-integer? value)

    (error
     'itinerary-rules
     "max-daily-activities must be a positive integer"))

  value)


(define (parse-free-time rule)

  (unless
      (= (length rule) 2)

    (error
     'itinerary-rules
     "keep-free-time requires exactly one value"))

  (define value
    (second rule))

  (unless
      (valid-nonnegative-number? value)

    (error
     'itinerary-rules
     "keep-free-time must be a nonnegative number"))

  value)


(define (parse-budget-limit rule)

  (unless
      (= (length rule) 2)

    (error
     'itinerary-rules
     "budget-limit requires exactly one value"))

  (define value
    (second rule))

  (unless
      (valid-nonnegative-number? value)

    (error
     'itinerary-rules
     "budget-limit must be a nonnegative number"))

  value)


(define (parse-protected-plan rule)

  (unless
      (= (length rule) 2)

    (error
     'itinerary-rules
     "protect requires exactly one plan name"))

  (define value
    (second rule))

  (unless
      (and
       (string? value)
       (not
        (string=?
         (string-trim value)
         "")))

    (error
     'itinerary-rules
     "protect requires a non-empty plan name"))

  value)


;; ============================================================
;; INTERPRETER
;; ============================================================

(define (interpret-itinerary-rules program)

  ;; ----------------------------------------------------------
  ;; Validate program structure
  ;; ----------------------------------------------------------

  (unless
      (and
       (list? program)
       (not (empty? program))
       (equal?
        (first program)
        'itinerary-rules))

    (error
     'itinerary-rules
     "program must begin with itinerary-rules"))

  (define rules
    (rest program))

  ;; ----------------------------------------------------------
  ;; Validate rule names
  ;; ----------------------------------------------------------

  (for-each

   (lambda (rule)

     (define name
       (rule-name rule))

     (unless
         (member
          name
          '(no-overlap
            max-daily-activities
            keep-free-time
            budget-limit
            protect))

       (error
        'itinerary-rules
        (format
         "unknown DSL rule: ~a"
         name))))

   rules)

  ;; ----------------------------------------------------------
  ;; Locate rules
  ;; ----------------------------------------------------------

  (define overlap-rule
    (find-rule
     'no-overlap
     rules))

  (define max-daily-rule
    (find-rule
     'max-daily-activities
     rules))

  (define free-time-rule
    (find-rule
     'keep-free-time
     rules))

  (define budget-rule
    (find-rule
     'budget-limit
     rules))

  (define protected-rules
    (find-rules
     'protect
     rules))

  ;; ----------------------------------------------------------
  ;; Interpret
  ;; ----------------------------------------------------------

  (define no-overlap
    (if overlap-rule
        (parse-no-overlap
         overlap-rule)
        #f))

  (define max-daily-activities
    (if max-daily-rule
        (parse-max-daily-activities
         max-daily-rule)
        #f))

  (define keep-free-time
    (if free-time-rule
        (parse-free-time
         free-time-rule)
        0))

  (define budget-limit
    (if budget-rule
        (parse-budget-limit
         budget-rule)
        #f))

  (define protected-plans
    (map
     parse-protected-plan
     protected-rules))

  ;; ----------------------------------------------------------
  ;; Structured result
  ;; ----------------------------------------------------------

  (hash
   'no_overlap
   no-overlap

   'max_daily_activities
   max-daily-activities

   'keep_free_time_hours
   keep-free-time

   'budget_limit
   budget-limit

   'protected_plans
   protected-plans))


;; ============================================================
;; JSON
;; ============================================================

(define (rules->json rules)

  (jsexpr->string
   rules))


;; ============================================================
;; EXAMPLE DSL PROGRAM
;; ============================================================

(define example-itinerary-rules

  '(itinerary-rules

     (no-overlap)

     (max-daily-activities 4)

     (keep-free-time 2)

     (budget-limit 300)

     (protect "Colosseum Tour")

     (protect "Dinner Reservation")))


;; ============================================================
;; DISPLAY
;; ============================================================

(define (display-rules rules)

  (displayln
   "Voyamesh Itinerary Rules DSL")

  (displayln
   "----------------------------")

  (printf
   "Prevent Overlap: ~a\n"
   (hash-ref
    rules
    'no_overlap))

  (printf
   "Maximum Daily Activities: ~a\n"
   (hash-ref
    rules
    'max_daily_activities))

  (printf
   "Free Time Hours: ~a\n"
   (hash-ref
    rules
    'keep_free_time_hours))

  (printf
   "Budget Limit: ~a\n"
   (hash-ref
    rules
    'budget_limit))

  (printf
   "Protected Plans: ~a\n"
   (hash-ref
    rules
    'protected_plans)))


;; ============================================================
;; TESTS
;; ============================================================

(module+ test

  (require rackunit)

  (define result
    (interpret-itinerary-rules
     example-itinerary-rules))

  ;; 1
  (check-true
   (hash-ref
    result
    'no_overlap))

  ;; 2
  (check-equal?
   (hash-ref
    result
    'max_daily_activities)
   4)

  ;; 3
  (check-equal?
   (hash-ref
    result
    'keep_free_time_hours)
   2)

  ;; 4
  (check-equal?
   (hash-ref
    result
    'budget_limit)
   300)

  ;; 5
  (check-equal?
   (hash-ref
    result
    'protected_plans)
   '("Colosseum Tour"
     "Dinner Reservation"))

  ;; ----------------------------------------------------------
  ;; Defaults
  ;; ----------------------------------------------------------

  (define default-result
    (interpret-itinerary-rules
     '(itinerary-rules)))

  ;; 6
  (check-false
   (hash-ref
    default-result
    'no_overlap))

  ;; 7
  (check-false
   (hash-ref
    default-result
    'max_daily_activities))

  ;; 8
  (check-equal?
   (hash-ref
    default-result
    'keep_free_time_hours)
   0)

  ;; 9
  (check-false
   (hash-ref
    default-result
    'budget_limit))

  ;; 10
  (check-equal?
   (hash-ref
    default-result
    'protected_plans)
   '())

  ;; ----------------------------------------------------------
  ;; Invalid maximum daily activities
  ;; ----------------------------------------------------------

  ;; 11
  (check-exn
   exn:fail?
   (lambda ()
     (interpret-itinerary-rules
      '(itinerary-rules
        (max-daily-activities 0)))))

  ;; ----------------------------------------------------------
  ;; Invalid free time
  ;; ----------------------------------------------------------

  ;; 12
  (check-exn
   exn:fail?
   (lambda ()
     (interpret-itinerary-rules
      '(itinerary-rules
        (keep-free-time -2)))))

  ;; ----------------------------------------------------------
  ;; Invalid budget
  ;; ----------------------------------------------------------

  ;; 13
  (check-exn
   exn:fail?
   (lambda ()
     (interpret-itinerary-rules
      '(itinerary-rules
        (budget-limit -50)))))

  ;; ----------------------------------------------------------
  ;; Empty protected plan
  ;; ----------------------------------------------------------

  ;; 14
  (check-exn
   exn:fail?
   (lambda ()
     (interpret-itinerary-rules
      '(itinerary-rules
        (protect "")))))

  ;; ----------------------------------------------------------
  ;; Unknown rule
  ;; ----------------------------------------------------------

  ;; 15
  (check-exn
   exn:fail?
   (lambda ()
     (interpret-itinerary-rules
      '(itinerary-rules
        (delete-everything))))))


;; ============================================================
;; MAIN
;; ============================================================

(module+ main

  (define result
    (interpret-itinerary-rules
     example-itinerary-rules))

  (display-rules
   result)

  (newline)

  (displayln
   "JSON:")

  (displayln
   (rules->json
    result)))